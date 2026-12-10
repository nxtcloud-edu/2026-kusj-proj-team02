"""Stateless conversation controller. Models propose; this code executes."""
from collections import Counter
import json
import re
import time

from ..domain.conversation import ChatRequest, ChatState, TurnIntent
from ..repositories import mysql
from .ai_explanation import invoke_explainer
from .recommendations import conversation_step, load_catalog, recommend_benefits

BASIC_QUESTIONS = {
    "studentStatus": "현재 학적을 알려주세요.",
    "age": "만 나이는 몇 세인가요?",
    "citizenship": "국적을 알려주세요.",
}
HELP = "지원금·혜택 추천, 조건 수정, 결과 필터·정렬, 혜택의 판정 이유와 공식 신청 안내를 도와드려요."
CHAT_REQUEST_BUDGET_SECONDS = 18.0
MIN_SUGGESTION_BUDGET_SECONDS = 2.0
MAX_SUGGESTIONS = 5

QUESTION_VALUE_RULES = {
    "studentStatus": {"type": "enum", "values": ["enrolled", "new", "leave", "graduated"]},
    "age": {"type": "integer", "min": 14, "max": 100},
    "citizenship": {"type": "enum", "values": ["KR", "other"]},
    "incomeBracket": {"type": "integer", "min": 1, "max": 10},
    "gradeScore": {"type": "integer", "min": 0, "max": 100},
    "housing": {"type": "enum", "values": ["withParents", "separateRent", "other"]},
    "ownsHome": {"type": "boolean"},
    "participatingRegion": {"type": "boolean"},
}


def output(state: ChatState, kind: str, message: str, **extra) -> dict:
    return {"state": state.model_dump(exclude_none=True), "kind": kind, "message": message, **extra}


def _allowed_values(question: dict) -> dict:
    field = question["field"]
    values = dict(QUESTION_VALUE_RULES[field])
    values["allowUnknown"] = bool(question.get("canSkip"))
    return values


def _question_context(question: dict, catalog: list[dict]) -> dict:
    field = question["field"]
    related = []
    for benefit in catalog:
        rules = []
        for index, rule in enumerate(benefit.get("rules", [])):
            if rule.get("field") != field:
                continue
            rules.append({
                "basisId": f"{benefit['id']}:rule:{index}",
                "label": rule.get("label", ""),
                "value": rule.get("value"),
            })
        if rules:
            related.append({
                "id": benefit["id"],
                "name": benefit.get("name", ""),
                "officialUrl": benefit.get("officialUrl", ""),
                "sourceNote": benefit.get("sourceNote", ""),
                "rules": rules,
            })
    try:
        official_sources = mysql.official_context([benefit["id"] for benefit in related])
    except Exception:
        # Suggestions are optional; a source-read failure must not block the deterministic question.
        official_sources = []
    return {
        "question": {
            "field": field,
            "prompt": question["prompt"],
            "canSkip": bool(question.get("canSkip")),
        },
        "allowedValues": _allowed_values(question),
        "catalog": related,
        "officialSources": official_sources,
    }


def _valid_answer_value(field: str, value, can_skip: bool) -> bool:
    if value == "unknown":
        return can_skip
    rule = QUESTION_VALUE_RULES.get(field)
    if not rule:
        return False
    if rule["type"] == "integer":
        return type(value) is int and rule["min"] <= value <= rule["max"]
    if rule["type"] == "boolean":
        return type(value) is bool
    return isinstance(value, str) and value in rule["values"]


def _answer_value_matches_text(field: str, value, text: str) -> bool:
    normalized = re.sub(r"\s+", "", text.casefold())
    if value == "unknown":
        return any(token in normalized for token in ("모르", "모름", "건너", "확인어려"))
    if type(value) is int:
        return set(re.findall(r"(?<!\d)\d+(?!\d)", text)) == {str(value)}
    if type(value) is bool:
        negative = any(token in normalized for token in ("아니", "없", "않", "아니다"))
        positive = any(token in normalized for token in ("예", "맞", "있", "참여", "거주"))
        return negative is (not value) and (negative or positive)
    tokens = {
        "studentStatus": {
            "enrolled": ("재학", "재학생"), "new": ("신입", "입학예정"),
            "leave": ("휴학",), "graduated": ("졸업",),
        },
        "citizenship": {"KR": ("대한민국", "한국"), "other": ("기타", "외국")},
        "housing": {
            "withParents": ("부모", "같이"), "separateRent": ("별도", "월세"), "other": ("기타",),
        },
    }
    if any(token in normalized for token in ('아니', '않', '없', '모르')):
        return False
    return any(token in normalized for token in tokens.get(field, {}).get(value, ()))


def _suggested_replies(question: dict, catalog: list[dict], deadline: float | None = None) -> list[dict]:
    if deadline is not None and deadline - time.monotonic() < MIN_SUGGESTION_BUDGET_SECONDS:
        return []
    context = _question_context(question, catalog)
    try:
        remaining = (deadline - time.monotonic()) if deadline is not None else 15.0
        if remaining < MIN_SUGGESTION_BUDGET_SECONDS:
            return []
        response = invoke_explainer({"task": "suggest_answers", **context},
                                    read_timeout=max(1.0, min(10.0, remaining - 1.1)))
    except Exception:
        return []
    raw = response.get("suggestions", []) if isinstance(response, dict) else []
    if not isinstance(raw, list):
        return []
    basis_ids = {
        rule["basisId"]
        for benefit in context["catalog"]
        for rule in benefit["rules"]
    }
    basis_ids.update(source["chunkId"] for source in context["officialSources"] if source.get("chunkId"))
    replies = []
    seen = set()
    for candidate in raw[:20]:
        if not isinstance(candidate, dict) or set(candidate) - {"label", "text", "answerValue", "basisIds"}:
            continue
        label = candidate.get("label")
        text = candidate.get("text")
        value = candidate.get("answerValue")
        candidate_basis = candidate.get("basisIds", [])
        if not isinstance(label, str) or not isinstance(text, str) or not isinstance(candidate_basis, list):
            continue
        label, text = label.strip(), text.strip()
        if not 1 <= len(label) <= 32 or not 1 <= len(text) <= 120:
            continue
        if re.search(r'https?://|www\.|지원\s*가능|자격\s*충족|신청\s*완료|평균', label + text):
            continue
        if value != 'unknown' and not candidate_basis:
            continue
        if any(not isinstance(item, str) or item not in basis_ids for item in candidate_basis):
            continue
        if not _valid_answer_value(question["field"], value, bool(question.get("canSkip"))):
            continue
        if not _answer_value_matches_text(question["field"], value, text) or not _answer_value_matches_text(question["field"], value, label):
            continue
        key = json.dumps(value, ensure_ascii=False, sort_keys=True)
        if key in seen:
            continue
        seen.add(key)
        replies.append({"label": label, "text": text})
        if len(replies) == MAX_SUGGESTIONS:
            break
    return replies


def _question_with_replies(question: dict, catalog: list[dict], deadline: float | None = None) -> dict:
    return {**question, "suggestedReplies": _suggested_replies(question, catalog, deadline)}


def _model_timeout(deadline: float) -> float:
    remaining = deadline - time.monotonic() - 1.1
    if remaining < 1:
        raise TimeoutError('request budget exhausted')
    return min(10.0, remaining)


def advance(state: ChatState, catalog: list[dict] | None = None, deadline: float | None = None) -> dict:
    catalog = load_catalog() if catalog is None else catalog
    profile = state.profile.model_dump(exclude_none=True)
    for field, prompt in BASIC_QUESTIONS.items():
        if field not in profile:
            return output(state, "question", prompt, question=_question_with_replies({
                "field": field, "prompt": prompt, "canSkip": field != "age", "benefitCount": 0,
            }, catalog, deadline))
    step = conversation_step(profile, state.query, sort=state.sort, filters=state.filters.model_dump(), catalog=catalog)
    if step["stage"] == "question":
        return output(state, "question", step["question"]["prompt"],
                      question=_question_with_replies(step["question"], catalog, deadline))
    return output(state, "results", "확인한 조건으로 혜택을 비교했어요.", recommendation=step)


def chat(request: ChatRequest) -> dict:
    state = request.state
    deadline = time.monotonic() + CHAT_REQUEST_BUDGET_SECONDS
    # Explicit UI confirmation/selection is ordinary user input, never a model permission.
    # No writes or privileged operations exist on this endpoint.
    if request.action in ("confirm", "continue"):
        return advance(state, deadline=deadline)

    catalog = load_catalog()
    profile = state.profile.model_dump(exclude_none=True)
    missing = next((key for key in BASIC_QUESTIONS if key not in profile), None)
    question = ({"field": missing, "prompt": BASIC_QUESTIONS[missing], "benefitCount": 0, "canSkip": missing != "age"} if missing
                else conversation_step(profile, "", catalog=catalog).get("question"))
    try:
        response = invoke_explainer({
            "task": "interpret", "message": request.message,
            "state": state.model_dump(exclude_none=True),
            "question": question,
            "catalog": [{"id": row["id"], "name": row["name"], "category": row["category"],
                         "provider": row["provider"]} for row in catalog],
            "schema": TurnIntent.model_json_schema(),
        }, read_timeout=_model_timeout(deadline))
        intent = TurnIntent.model_validate(response["intent"])
        patch = intent.profile.model_dump(exclude_none=True)
        # Each extracted condition must cite this user's message. Confirmation follows.
        if any(not intent.quotes.get(key, "").strip() or intent.quotes[key] not in request.message for key in patch):
            raise ValueError("ungrounded profile patch")
    except Exception:
        # Never show model text, provider exceptions, or raw payloads to the user/logs.
        return output(state, "fallback", "자연어 이해를 사용할 수 없어요. 입력은 유지했어요. 다시 시도하거나 오프라인 예시로 체험해 주세요.", question=question)

    if intent.action == "out_of_scope":
        return output(state, "message", HELP)
    if intent.action == "help":
        reason = (f" 현재 질문은 {question['benefitCount']}개 혜택의 조건을 확인하는 데 필요해요." if question and question["benefitCount"]
                  else " 기본 정보는 지원 대상 조건을 비교하는 데 사용해요.")
        return output(state, "message", HELP + reason + " 모르는 조건은 건너뛸 수 있어요.", question=question)
    if intent.action == "reset":
        return output(state, "confirm", "현재 조건을 지우고 새로 시작할까요?", proposal=ChatState().model_dump(exclude_none=True))

    next_state = state.model_copy(deep=True)
    if intent.query is not None:
        next_state.query = intent.query
    if intent.sort is not None:
        next_state.sort = intent.sort
    if intent.filters is not None:
        for field in ("category", "provider"):
            value = getattr(intent.filters, field)
            if value is not None and value not in {row[field] for row in catalog}:
                return output(state, "message", "등록된 분야 또는 기관으로 조건을 다시 알려주세요.")
        next_state.filters = intent.filters
    current = state.profile.model_dump(exclude_none=True)
    changed = {key: value for key, value in patch.items() if key not in current or current[key] != value}
    if changed:
        next_state.profile = state.profile.model_validate({**current, **changed})
        return output(state, "confirm", "이렇게 이해했어요. 조건을 확인한 뒤 적용해 주세요.",
                      proposal=next_state.model_dump(exclude_none=True))

    if intent.action == "explain":
        if intent.benefitId not in {row["id"] for row in catalog}:
            return output(state, "message", "어떤 혜택이 궁금한가요? 혜택 이름을 알려주세요.")
        # Explain known conditions even when optional fields are still unanswered.
        if any(key not in current for key in BASIC_QUESTIONS):
            return advance(state, catalog, deadline)
        ranked = recommend_benefits(current, state.query, catalog=catalog)
        selected = [row for row in ranked["results"] if row["id"] == intent.benefitId]
        if not selected:
            return output(state, "message", "현재 공고를 확인할 수 없어요. 다시 추천을 요청해 주세요.")
        # Render authoritative reasons directly; never let model prose contradict them.
        row = selected[0]
        message = row["name"] + "의 판정 근거예요. " + " ".join(reason["text"] for reason in row["reasons"])
        ranked.update(results=selected, count=1, evidence=[hit for hit in ranked["evidence"] if hit["benefitSlug"] == row["id"]])
        return output(state, "results", message, recommendation=ranked)
    return advance(next_state, catalog, deadline)
