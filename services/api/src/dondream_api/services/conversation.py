"""Stateless conversation controller. Models propose; this code executes."""
from collections import Counter
from contextvars import ContextVar
import json
import re
import time

from ..domain.eligibility import period_state
from ..domain.conversation import ChatRequest, ChatState, TurnIntent
from ..repositories import mysql
from .ai_explanation import invoke_explainer
from .recommendations import catalog_for_scope, conversation_step, education_search_context, load_catalog, recommend_benefits
from .official_search import EXTRA, topic_for, official_search
from .recommendations import named_benefits
from .scholarships import campus_turn
from .region_scope import resolve_region_scope, detect_region_scope
from .answers import INFORMATION, answer_information, requested_sections
from .recommendations import candidates, compact, QUESTIONS

prepared = ContextVar("prepared_intent", default=None)


def interpret_once(payload, **kwargs):
    intent = prepared.get()
    if intent is not None:
        return {"intent":intent.model_dump(exclude_none=True)}
    return invoke_explainer(payload, **kwargs)


composing = ContextVar("composing", default=None)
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
    "query": {"type": "query", "maxLength": 32},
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


def _assistant_message(reply: str | None, user_message: str) -> str | None:
    """Accept only a short conversational acknowledgement, never a model decision."""
    if not isinstance(reply, str):
        return None
    reply = reply.strip()
    if not 2 <= len(reply) <= 240:
        return None
    if re.search(r"https?://|www\.|지원\s*(가능|대상|받을 수)|자격\s*(충족|적합)|대상자로\s*확정|신청\s*(완료|승인)|지급\s*(확정|예정|가능)", reply, re.I):
        return None
    mentioned_numbers = set(re.findall(r"(?<!\d)\d+(?!\d)", user_message))
    if set(re.findall(r"(?<!\d)\d+(?!\d)", reply)) - mentioned_numbers:
        return None
    return reply


def _allowed_values(question: dict) -> dict:
    field = question["field"]
    values = dict(QUESTION_VALUE_RULES[field])
    if field == "incomeBracket":
        values["alternateBands"] = list("가나다라마")
    values["allowUnknown"] = bool(question.get("canSkip"))
    return values


def _question_context(question: dict, catalog: list[dict]) -> dict:
    field = question["field"]
    if field == "query":
        return {
            "question": {"field": field, "prompt": question["prompt"], "canSkip": True},
            "allowedValues": {"type": "query", "maxLength": 32, "allowUnknown": False},
            "catalog": [{
                "id": benefit["id"], "name": benefit.get("name", ""),
                "category": benefit.get("category", ""), "summary": benefit.get("summary", ""),
                "regions": benefit.get("regions") or ["national"],
            } for benefit in catalog[:40]],
            "officialSources": [],
        }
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
    if field == "incomeBracket" and value in ("가", "나", "다", "라", "마"):
        return True
    rule = QUESTION_VALUE_RULES.get(field)
    if not rule:
        return False
    if rule["type"] == "query":
        return isinstance(value, str) and 2 <= len(value.strip()) <= rule["maxLength"] and not re.search(r"https?://|www\.", value, re.I)
    if rule["type"] == "integer":
        return type(value) is int and rule["min"] <= value <= rule["max"]
    if rule["type"] == "boolean":
        return type(value) is bool
    return isinstance(value, str) and value in rule["values"]


def _answer_value_matches_text(field: str, value, text: str) -> bool:
    normalized = re.sub(r"\s+", "", text.casefold())
    if field == "query":
        expected = re.sub(r"\s+", "", value.casefold())
        return bool(expected) and expected in normalized
    if value == "unknown":
        return any(token in normalized for token in ("모르", "모름", "건너", "확인어려"))
    if field in ("incomeBracket", "gradeScore"):
        return direct_answer(field, text) == value
    if type(value) is int:
        return set(re.findall(r"(?<!\d)\d+(?!\d)", text)) == {str(value)}
    if type(value) is bool:
        negative = any(token in normalized for token in ("아니", "없", "않", "아니다"))
        positive = any(token in normalized for token in ("네", "응", "예", "맞", "있", "참여", "거주"))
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


def _query_suggestion_is_grounded(value: str, benefit_ids: list[str], catalog: list[dict]) -> bool:
    compact_query = re.sub(r"[^0-9a-z가-힣]", "", value.casefold())
    allowed = {"대학생", "혜택", "지원", "지원금", "찾기", "알려줘", "궁금"}
    for benefit in catalog:
        if benefit["id"] not in benefit_ids:
            continue
        source = " ".join(str(benefit.get(key, "")) for key in ("name", "category", "summary"))
        tokens = [token for token in re.findall(r"[0-9a-z가-힣]+", source.casefold()) if len(token) >= 2 and token not in allowed]
        if any(re.sub(r"[^0-9a-z가-힣]", "", token) in compact_query for token in tokens):
            return True
    return False


def _suggested_replies(question: dict, catalog: list[dict], deadline: float | None = None) -> list[dict]:
    if deadline is not None and deadline - time.monotonic() < MIN_SUGGESTION_BUDGET_SECONDS:
        return []
    if question["field"] == "query":
        catalog = [row for row in catalog if period_state(row["period"]) != "closed"]
    context = _question_context(question, catalog)
    try:
        remaining = (deadline - time.monotonic()) if deadline is not None else 15.0
        if remaining < MIN_SUGGESTION_BUDGET_SECONDS:
            return []
        response = invoke_explainer({"task": "suggest_answers", **context},
                                    read_timeout=max(1.0, min(3.5, remaining - 1.1)))
    except Exception:
        return []
    return validate_suggestions(question, context, response)


def validate_suggestions(question, context, response):
    raw = response.get("suggestions", []) if isinstance(response, dict) else []
    if not isinstance(raw, list):
        return []
    basis_ids = ({benefit["id"] for benefit in context["catalog"]} if question["field"] == "query" else {
        rule["basisId"]
        for benefit in context["catalog"]
        for rule in benefit["rules"]
    })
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
        if isinstance(value, str):
            value_rule = QUESTION_VALUE_RULES.get(question["field"], {})
            if value_rule.get("type") == "integer" and re.fullmatch(r"\d+", value):
                value = int(value)
            elif value_rule.get("type") == "boolean" and value in {"true", "false"}:
                value = value == "true"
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
        if question["field"] == "query" and not _query_suggestion_is_grounded(value, candidate_basis, context["catalog"]):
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
    if composing.get() is not None:
        if question["field"] == "query":
            catalog = [row for row in catalog if period_state(row["period"]) != "closed"]
        return {**question, "_examples": _question_context(question, catalog)}
    return {**question, "suggestedReplies": _suggested_replies(question, catalog, deadline)}


def _model_timeout(deadline: float) -> float:
    remaining = deadline - time.monotonic() - 1.1
    if remaining < 1:
        raise TimeoutError('request budget exhausted')
    return min(6.0, remaining)


def official_answer(state, text, topic, cards, sections, previous=None):
    """Reference-only conversation. Re-read the scoped records every turn."""
    state.queryConfirmed = True
    state.filters = type(state.filters)()
    state.focusedBenefitId = state.comparisonIds = None
    state.lastIntent = "discover"
    state.askedCount = 0
    state.officialFocus = "list"
    ranked = recommend_benefits(state.profile.model_dump(), "", catalog=[], region_scope=state.regionScope)
    index = next((i for i, pattern in enumerate(("첫번째|첫째|1번", "두번째|둘째|2번", "세번째|셋째|3번"))
                  if re.search(pattern, compact(text))), None)
    selected = next((c for c in cards if compact(c["name"]) in compact(text)), None)
    if index is not None:
        selected = cards[index] if index < len(cards) else None
    elif not selected and previous:
        selected = next((c for c in cards if c.get("id") == previous), None)
    elif not selected and len(cards) == 1:
        selected = cards[0]
    if selected:
        state.officialFocus = selected["id"]
    if not sections and (index is not None or (selected and previous)):
        sections = ["overview"]
    if "compare" in sections and len(cards) >= 2:
        blocks = [{"type": "compare", "title": c["name"],
                   "lines": [c.get("target") or "대상 확인 필요", c.get("period") or "접수 기간 확인 필요"]}
                  for c in cards[:2]]
    elif "compare" in sections:
        blocks = [{"type": "notice", "title": "비교할 공고가 부족해요", "lines": ["다른 분야나 지역을 알려 주세요."]}]
    elif sections and selected:
        fields = {"overview": ("제도 소개", "summary", "benefit"), "benefit": ("지원 내용", "benefit"),
                  "eligibility": ("자격 확인 전", "check", "target", "criteria"),
                  "application": ("신청 방법", "period", "method"), "documents": ("준비 서류", "documents", "forms")}
        blocks = []
        for section in sections:
            label, *keys = fields[section]
            lines = list(dict.fromkeys(selected[k] for k in keys if selected.get(k)))
            if section == "eligibility":
                lines.append("최종 자격은 기관에서 확인하세요." if selected.get("check")
                             else "이 공고는 자격을 판정하지 않았어요. 기관의 세부 조건을 확인하세요.")
            if section == "application" and not selected.get("method"):
                lines.append("신청 절차는 공식 안내에서 확인하세요.")
            blocks.append({"type": section, "title": label + " · " + selected["name"],
                           "lines": lines or ["등록된 정보가 부족해요. 공식 안내에서 확인해 주세요."]})
    else:
        blocks = [{"type": "notice", "title": f"{topic} 관련 공식 공고 {len(cards)}건",
                   "lines": ["공고를 펼쳐 보거나 ‘첫 번째 신청 방법’처럼 물어보세요. 자격은 추가 확인이 필요해요."]}]
    return output(state, "results", "\n".join(b["title"] + "\n" + "\n".join(b["lines"]) for b in blocks),
                  blocks=blocks, recommendation=ranked, official=cards)


def advance(state: ChatState, catalog: list[dict] | None = None, deadline: float | None = None,
            assistant_message: str | None = None) -> dict:
    region_scope = state.regionScope
    state = state.model_copy(update={"regionScope": region_scope})
    all_catalog = load_catalog() if catalog is None else catalog
    profile = state.profile.model_dump(exclude_none=True)
    catalog = catalog_for_scope(all_catalog, region_scope)
    for field, prompt in BASIC_QUESTIONS.items():
        if field not in profile and not state.explore:
            return output(state, "question", prompt, question=_question_with_replies({
                "field": field, "prompt": prompt, "canSkip": field != "age", "benefitCount": 0,
            }, catalog, deadline), **({"assistantMessage": assistant_message} if assistant_message else {}))
    if state.query.strip() and not state.queryConfirmed:
        state = state.model_copy(update={"queryConfirmed": True})
    if not state.queryConfirmed:
        prompt = "어떤 혜택을 찾고 있나요? 관심 분야나 궁금한 내용을 편하게 적어주세요."
        question = {"field": "query", "prompt": prompt, "canSkip": True, "benefitCount": len(all_catalog)}
        return output(state, "question", prompt,
                      question=_question_with_replies(question, all_catalog, deadline),
                      **({"assistantMessage": assistant_message} if assistant_message else {}))
    topic = topic_for(state.query)
    if topic and (topic in EXTRA or not candidates(catalog, state.query)) and not named_benefits(catalog, state.query):
        cards = official_search(topic, region_scope, profile=profile, local_only=True)["results"][:3]
        if cards:
            return official_answer(state, state.query, topic, cards, requested_sections(state.query))
    state.officialFocus = None
    context = education_search_context(state.education.model_dump(exclude_none=True))
    step = conversation_step(profile, state.query, sort=state.sort, filters=state.filters.model_dump(),
                             catalog=catalog, search_context=context, region_scope=region_scope)
    ranked = step if step["stage"] == "results" else recommend_benefits(
        profile, state.query, sort=state.sort, filters=state.filters.model_dump(),
        catalog=catalog, search_context=context, region_scope=region_scope)
    rows = ranked["results"]
    if state.focusedBenefitId not in {row["id"] for row in rows}:
        state.focusedBenefitId = rows[0]["id"] if len(rows) == 1 else None
    if state.comparisonIds and not set(state.comparisonIds).issubset({row["id"] for row in rows}):
        state.comparisonIds = None
    state.lastIntent = "discover"
    cards = official_search(topic, region_scope, profile=profile, local_only=True)["results"][:3] if topic else []
    if step["stage"] == "question" and (state.askedCount or 0) < 3:
        related = candidates(catalog, state.query)
        field = step["question"]["field"]
        targets = [row["name"] for row in related if any(rule["field"] == field for rule in row["rules"])]
        intro = " · ".join(targets[:2]) + "에 필요한 정보를 확인할게요."
        return output(state, "question", step["question"]["prompt"], recommendation=ranked, official=cards or None,
                      question=_question_with_replies(step["question"], related, deadline),
                      assistantMessage=assistant_message or intro)
    message = "확인한 조건으로 혜택을 비교했어요."
    if not rows:
        message = ("필터에 맞는 혜택이 없어요. 필터를 해제해 보세요." if ranked["totalCount"] else
                   "등록된 혜택 중 일치하는 항목이 없어요. 다른 분야를 선택하거나 전체 혜택을 둘러보세요.")
        if cards and not ranked["totalCount"]:
            message = "자격을 확정할 수 있는 혜택은 아직 없어요. 관련 공식 공고에서 대상과 신청 방법을 확인해 보세요."
        assistant_message = None
    elif len(rows) == 1:
        row = rows[0]
        message = row["name"] + " · " + row["benefit"] + "\n" + (
            "접수가 끝났어요. 기관에서 다음 모집 공고를 확인하세요." if row["periodState"] == "closed"
            else " · ".join(r["text"] for r in row["reasons"] if r["tone"] != "pass")
            or "입력한 조건이 충족돼요. 신청 방법과 준비물을 확인하세요.")
    elif len(rows) > 1:
        message = f"관련 혜택 {len(rows)}개를 찾았어요. " + " · ".join(row["name"] for row in rows[:3])
        if len(rows) > 3:
            message += f" 외 {len(rows) - 3}개"
        message += "\n두 혜택을 선택해 비교하거나, 궁금한 제도를 물어보세요."
    return output(state, "results", message, recommendation=ranked,
                  official=cards or None,
                  blocks=[{"type": "results" if rows else "empty",
                           "title": "맞춤 혜택" if rows else ("관련 공식 공고" if cards else "검색 범위를 넓혀 보세요"), "lines": message.splitlines()}],
                  **({"assistantMessage": assistant_message} if assistant_message else {}))


def direct_answer(field, text):
    if field not in QUESTIONS:
        return None
    if re.search(r"\d\s+\d", text):
        return None
    text = re.sub(r"\s+", "", text).rstrip(".!")
    if text in {"모름", "모르겠어요", "잘모르겠어요", "몰라", "몰라요", "건너뛰기", "패스"}:
        return "unknown"
    if field == "incomeBracket":
        text = re.sub(r"^(?:학자금)?(?:지원|소득)?구간(?:은|이)?", "", text)
    if field == "gradeScore":
        text = re.sub(r"^(?:직전학기)?백분위(?:점수)?(?:는|가)?", "", text)
    if field == "incomeBracket" and re.fullmatch("[가나다라마](구간)?(이에요|입니다|예요)?", text):
        return text[0]
    if field == "housing":
        return {"부모님과거주": "withParents", "부모님과살아요": "withParents",
                "별도월세거주": "separateRent", "월세": "separateRent", "기타": "other"}.get(text)
    if field == "participatingRegion" and re.fullmatch(r"(네|응|예)?참여지역(이야|입니다|이에요|에살아요)", compact(text)):
        return True
    if field == "ownsHome" and text in {"없어요", "있어요", "없어", "있어"}:
        return text.startswith("있")
    if field in {"participatingRegion", "ownsHome"}:
        if text in {"네", "예", "응", "맞아요"}:
            return True
        if text in {"아니요", "아니오", "아니"}:
            return False
    if field in {"incomeBracket", "gradeScore"}:
        unit = "구간" if field == "incomeBracket" else "점"
        match = re.fullmatch(r"(\d{1,3})(?:" + unit + r"(?:이에요|입니다|이요|이야|인데요)?)?", text)
        if match and _valid_answer_value(field, int(match[1]), True):
            return int(match[1])
    return None


def current_question(profile, state, catalog):
    if state.officialFocus or not state.queryConfirmed or (state.askedCount or 0) >= 3:
        return None
    return conversation_step(profile, state.query, catalog=catalog, filters=state.filters.model_dump(),
                             region_scope=state.regionScope, questions_only=True).get("question")


GUIDANCE = {
    "query": ("관심 분야나 고민을 한 가지 알려 주세요. 아직 정하지 않았다면 전체 혜택을 둘러볼 수 있어요.", ["장학금", "교통비", "월세"], "불필요한 질문을 줄이기 위해 관심 분야를 먼저 확인해요."),
    "incomeBracket": ("한국장학재단에서 안내받은 가~마 구간 또는 기존 1~10구간을 입력해 주세요. 소득 금액으로는 판단할 수 없어요.", ["가구간", "4구간"], "장학금마다 지원구간 기준이 달라요. 새 구간의 기준이 확인되지 않으면 확인 필요로 남겨요."),
    "gradeScore": ("평점 대신 성적표의 백분위 점수를 0~100 사이 정수로 알려 주세요.", ["85점", "90점"], "장학금 성적 기준과 비교해요. 평점을 임의로 환산하지 않아요."),
    "housing": ("부모님과 거주하는지, 따로 월세를 내는지 알려 주세요.", ["부모님과 거주", "별도 월세 거주", "기타"], "주거 지원의 독립 거주 조건을 확인해요."),
    "ownsHome": ("본인 명의의 주택이 있다면 예, 없다면 아니요를 선택해 주세요.", ["예", "아니요"], "무주택 조건을 확인해요."),
    "participatingRegion": ("참여 지역이면 예, 아니면 아니요를 선택해 주세요. 거주지 이름만으로 추정하지 않아요.", ["예", "아니요"], "K-패스는 주민등록 주소지의 참여 여부가 필요해요."),
}


def retry_question(original, question, why=False):
    field = question["field"]
    hint, examples, reason = GUIDANCE[field]
    state = original.model_copy(deep=True)
    if not why:
        state.retryCount = 2 if state.retryField == field else 1
        state.retryField = field
    message = reason if why else hint
    if state.retryCount == 2 and field != "query":
        message += " 지금은 건너뛰고 나중에 내 조건에서 수정해도 돼요."
    return output(state, "question", message,
                  question={**question, "suggestedReplies": [{"label": v, "text": v} for v in examples]},
                  blocks=[{"type": "hint" if why else "validation",
                           "title": "이 정보를 묻는 이유" if why else "답변을 다시 확인해 주세요", "lines": [message]}])


def public_scholarships(state):
    search = official_search("장학금", state.regionScope, profile=state.profile.model_dump(exclude_none=True),
                             local_only=True, limit=80)
    if search["status"] == "unavailable":
        raise ConnectionError("public scholarship search unavailable")
    cards = search["results"]
    prefs = state.preferences or []
    def fit(card):
        facts = " ".join(str(card.get(k, "")) for k in ("name","target","criteria","summary","benefit"))
        return sum(bool(re.search({"성적":"성적|학점|우수","소득 무관":"소득.*(?:무관|제한 없)"}.get(t,re.escape(t)), facts)) for t in prefs)
    if "소득 무관" in prefs:
        cards = [c for c in cards if not re.search("저소득|기초생활수급|소득.*(?:이하|미만)", str(c.get("target","")))]
    if "이공계" in prefs:
        cards = [c for c in cards if "이공계" in (c["name"] + str(c.get("summary", "")))]
    if set(prefs) - {"소득 무관", "교내", "교외", "학과", "사업단"}:
        cards = [c for c in cards if fit(c)]
    unique = {}
    for card in sorted(cards, key=fit, reverse=True):
        key = card.get("id") or card["url"]
        if key in ("gov24:B55252900005", "bokjiro:WLF00001071"):
            key = "stem-overview"
            card["notice"] = "이공계 사업 안내 · 새 모집 공고가 아닙니다."
        if key in unique:
            unique[key]["relatedSources"] = [dict(name=card["name"],url=card["url"])]
        else:
            unique[key] = card
    return list(unique.values())[:3]


def chat(request: ChatRequest) -> dict:
    state = request.state.model_copy(deep=True, update={"retryField": None, "retryCount": None})
    region_scope = resolve_region_scope(
        message=request.message if request.action == "message" else "",
        query=state.query if request.action == "onboard" else "",
        current=state.regionScope,
    )
    state = state.model_copy(update={"regionScope": region_scope})
    if state.query.strip() and not state.queryConfirmed:
        state = state.model_copy(update={"queryConfirmed": True})
    deadline = time.monotonic() + CHAT_REQUEST_BUDGET_SECONDS
    # Explicit UI confirmation/selection is ordinary user input, never a model permission.
    # No writes or privileged operations exist on this endpoint.
    school_text = request.state.query if request.action == "onboard" else request.message
    if not state.explore and re.search("우리학교|교내장학|학교장학|이공계|미래로|학과장학|성적우수", compact(school_text)):
        state.explore = "school"
    if state.explore:
        result = campus_turn(state, school_text, "message" if request.action == "onboard" else request.action,
                             lambda payload, **kw: interpret_once({**payload, "history": composing.get() or []}, **kw))
        if result is not None:
            return result
        if request.state.explore == "school" and state.explore == "public" and state.queryConfirmed:
            prefs = state.preferences or []
            cards = public_scholarships(state)
            answer = official_answer(state, "", "장학금", cards[:3], [])
            intro = (" · ".join(prefs) + " 조건을 유지했어요. " if prefs else "") + (
                "정부·지역 공고를 찾았어요. 모든 조건의 충족 여부는 확인이 필요해요." if cards else
                "정부·지역에서도 일치하는 공고를 확인하지 못했어요. 지역이나 조건을 바꿔 보세요.")
            answer["message"] = intro
            answer["blocks"] = [{"type":"notice", "title":"정부·지역 장학금", "lines":[intro]}]
            return answer
        if request.message.strip() in {"정부·지역 혜택", "청년 지원 혜택"}:
            state.query, state.queryConfirmed, state.askedCount = "", True, 3
            return advance(state, deadline=deadline)
    if request.action == "confirm":
        return advance(state, deadline=deadline)

    all_catalog = load_catalog()
    profile = state.profile.model_dump(exclude_none=True)
    catalog = catalog_for_scope(all_catalog, region_scope)
    if request.action == "message" and detect_region_scope(request.message):
        state.query = re.sub("서울|세종|전국", "", state.query).strip()
    allowed = {row["id"] for row in catalog}
    for prior in state.recentTurns or []:
        prior.ids = [key for key in prior.ids if key in allowed]
    if state.focusedBenefitId not in allowed:
        state.focusedBenefitId = None
    if state.comparisonIds:
        state.comparisonIds = list(dict.fromkeys(key for key in state.comparisonIds if key in allowed)) or None
    if request.action == "onboard":
        if state.query and requested_sections(state.query) and topic_for(state.query) not in EXTRA:
            return answer_information(state, catalog, state.query, TurnIntent(action="overview"), profile)
        return advance(state, all_catalog, deadline, "안녕하세요! 입력하신 정보로 맞춤 혜택을 살펴볼게요.")
    if request.action == "continue":
        if not state.queryConfirmed:
            state = state.model_copy(update={"queryConfirmed": True})
        else:
            current = current_question(profile, state, catalog)
            if current:
                state.profile = state.profile.model_copy(update={current["field"]: "unknown"})
                state.askedCount = (state.askedCount or 0) + 1
        return advance(state, all_catalog, deadline)

    missing = None if state.explore else next((key for key in BASIC_QUESTIONS if key not in profile), None)
    question = ({"field": missing, "prompt": BASIC_QUESTIONS[missing], "benefitCount": 0, "canSkip": missing != "age"} if missing
                else current_question(profile, state, catalog))
    text = request.message.strip()
    sections = requested_sections(text)
    matches = candidates(catalog, text)
    topic = topic_for(text)
    if not missing and not named_benefits(catalog, text) and not re.search("수정|정정|조건변경", compact(text)):
        previous = request.state.officialFocus
        follow = previous and not topic and not matches and (sections or re.search("번째|첫째|둘째|셋째|[123]번|그거|그건", compact(text)))
        if follow:
            topic = topic_for(state.query)
        if topic and (follow or topic in EXTRA or (not matches and topic not in ("청년", "대학생"))):
            cards = (public_scholarships(state) if follow and state.query == "장학금" and state.explore == "public" else
                     official_search(topic, region_scope, profile=profile, local_only=True)["results"][:3])
            if cards:
                if not follow:
                    state.query = text[:300]
                return official_answer(state, text, topic, cards, sections, previous if follow else None)
    state.officialFocus = None
    if not missing and not state.queryConfirmed and re.fullmatch(r"[\d\sㄱ-ㅎㅏ-ㅣ\W]+|네|예|아니요", text):
        return retry_question(request.state, {"field": "query", "canSkip": True, "benefitCount": len(all_catalog),
                                              "prompt": "어떤 혜택을 찾고 있나요?"})
    if (not missing and state.queryConfirmed and detect_region_scope(text)
            and re.search("바꿔|변경|말고|지역", text) and (not matches or matches == catalog)
            and not sections):
        state.filters = type(state.filters)()
        return advance(state, catalog, deadline, "검색 지역을 변경했어요. 거주 조건은 별도로 확인해 주세요.")
    if not missing and compact(text) in {"전체혜택", "전체혜택보기", "전체둘러보기", "필터해제", "필터전체초기화"}:
        state.filters = type(state.filters)()
        if "필터" not in text:
            state.query, state.queryConfirmed, state.askedCount = "", True, 0
        return advance(state, all_catalog, deadline)
    if not missing and question and (direct := direct_answer(question["field"], text)) is not None:
        state.profile = state.profile.model_copy(update={question["field"]: direct})
        state.askedCount = (state.askedCount or 0) + 1
        return advance(state, catalog, deadline, "확인했어요!")
    pending = not missing and question and question["field"] in GUIDANCE
    if pending and re.search(r"왜|묻는이유|물어보는이유", compact(text)) and not sections and not matches:
        return retry_question(request.state, question, why=True)
    answering = pending and not sections and not (matches and len(matches) < len(catalog)) and not re.search(
        "바꿔|변경|수정|찾아|추천|궁금|싶어|알려|비싸|비용|지원해|어디|어떻게|할인|혜택|말고|알고|궁금|보여|힘들|아끼|부담", text)
    if topic_for(text) and topic_for(text) != topic_for(state.query):
        answering = False
    if answering and re.search(r"아니|없|않|아님", text) and re.search("네|^예|있|맞아", text):
        return retry_question(request.state, question)
    if answering and (question["field"] in ("incomeBracket", "gradeScore") or
                      re.fullmatch(r"[\d\s.?!+가-힣-]{0,3}|[a-zA-Zㄱ-ㅎㅏ-ㅣ\W]+", text)
                      or re.search(r"아마|애매|반반|일수도|같기도|서울|세종", text)):
        return retry_question(request.state, question)
    failure = "provider"
    intent_schema = TurnIntent.model_json_schema()
    intent_schema["required"] = list(dict.fromkeys([*intent_schema.get("required", []), "reply"]))
    try:
        response = interpret_once({
            "task": "interpret", "message": request.message, "history": composing.get() or [],
            "state": state.model_dump(exclude_none=True, exclude={"education"}),
            "question": question,
            "catalog": [{"id": row["id"], "name": row["name"], "category": row["category"],
                         "provider": row["provider"]} for row in catalog],
            "schema": intent_schema,
        }, read_timeout=_model_timeout(deadline))
        failure = "invalid_response"
        intent = TurnIntent.model_validate(response["intent"])
        assistant_message = _assistant_message(intent.reply, request.message)
        patch = intent.profile.model_dump(exclude_none=True)
        # Each extracted condition must cite this user's message. Confirmation follows.
        if any(not intent.quotes.get(key, "").strip() or intent.quotes[key] not in request.message for key in patch):
            # A discovery can still use the user's explicit topic without applying
            # any of the unquoted profile suggestions.
            if (composing.get() is not None and matches and len(matches) < len(catalog)
                    and intent.action in {"discover","recommend"} and not re.search("변경|수정|정정",text)):
                patch = {}
                intent = TurnIntent(action="discover",query=text[:300])
            else:
                raise ValueError("ungrounded profile patch")
    except Exception:
        assistant_message, patch = None, {}
        if composing.get() is not None:
            return output(request.state, "fallback", "", failure=failure)
        if not missing and sections:
            intent = TurnIntent(action=sections[0])
        elif not missing and (topic_for(text) or (matches and (not state.queryConfirmed or len(matches) < len(catalog)))):
            intent = TurnIntent(action="discover", query=text[:300])
        else:
            return output(state, "fallback", "지금 문장을 해석하기 어려워요. 입력과 이전 결과는 유지했어요. 다시 시도하거나 분야를 선택해 주세요.",
                          failure=failure, question=question)

    if answering and (set(patch) != {question["field"]} or intent.action == "out_of_scope"
                      or not _answer_value_matches_text(question["field"], patch[question["field"]], text)):
        return retry_question(request.state, question)
    if pending and question["field"] in ("incomeBracket", "gradeScore") and question["field"] in patch:
        if direct_answer(question["field"], text) != patch[question["field"]]:
            return retry_question(request.state, question)
    if sections and not missing and not any(key in text for key in ("바꿔", "수정", "변경")):
        patch = {}
    explicit_topic = bool(matches) and len(matches) < len(catalog)
    if not missing and explicit_topic and not sections and not patch and intent.action in {"recommend", "discover", "out_of_scope"} and intent.filters is None and intent.sort is None:
        if intent.action == "out_of_scope":
            assistant_message = None
        intent = TurnIntent(action="discover", query=text[:300])
    if not missing and (sections or intent.action in INFORMATION) and not patch:
        result = answer_information(state, catalog, text, intent, profile)
        if result.get("references"):
            pending = current_question(profile, state, catalog)
            if pending:
                result["question"] = pending
        return result

    if not missing and topic_for(text) and not patch and intent.action in ("out_of_scope", "discover", "recommend") and intent.filters is None and intent.sort is None:
        intent = TurnIntent(action="discover", query=text[:300])
    if intent.action == "out_of_scope":
        return output(state, "message", HELP, **({"assistantMessage": assistant_message} if assistant_message else {}))
    if intent.action == "help":
        reason = (f" 현재 질문은 {question['benefitCount']}개 혜택의 조건을 확인하는 데 필요해요." if question and question["benefitCount"]
                  else " 기본 정보는 지원 대상 조건을 비교하는 데 사용해요.")
        return output(state, "message", HELP + reason + " 모르는 조건은 건너뛸 수 있어요.", question=question,
                      **({"assistantMessage": assistant_message} if assistant_message else {}))
    if intent.action == "reset":
        return output(state, "confirm", "현재 조건을 지우고 새로 시작할까요?",
                      proposal=ChatState().model_dump(exclude_none=True),
                      **({"assistantMessage": assistant_message} if assistant_message else {}))

    next_state = state.model_copy(deep=True)
    if not missing and ((not patch and (not state.queryConfirmed or intent.action == "discover" or intent.query is not None))
                        or (patch and explicit_topic and intent.query)):

        # Keep topic context separate from quoted personal conditions.
        query = text[:300] if matches or not intent.query else intent.query
        if patch:
            query = intent.query
        if query != state.query:
            next_state.filters = type(state.filters)()
            next_state.askedCount = 0
        next_state.query = query
        next_state.queryConfirmed = True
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
        if composing.get() is not None and explicit_topic and not re.search("변경|수정|바꿔|정정", text):
            preview = next_state.model_copy(deep=True, update={"profile":state.profile})
            preview.query = text[:300]
            preview.queryConfirmed = True
            next_state.query, next_state.queryConfirmed = preview.query, True
            turn = advance(preview, catalog, deadline)
            turn.update(kind="confirm", proposal=next_state.model_dump(exclude_none=True))
            turn.pop("question", None)
            return turn
        if (intent.action in {"recommend", "update_profile"} and question is not None
                and set(changed) == {question["field"]}
                and _valid_answer_value(question["field"], changed[question["field"]], bool(question.get("canSkip")))
                and _answer_value_matches_text(question["field"], changed[question["field"]], request.message)):
            if question["field"] in QUESTIONS:
                next_state.askedCount = min(3, (state.askedCount or 0) + 1)
            return advance(next_state, catalog, deadline, assistant_message)
        return output(state, "confirm", "이렇게 이해했어요. 조건을 확인한 뒤 적용해 주세요.",
                      proposal=next_state.model_dump(exclude_none=True),
                      **({"assistantMessage": assistant_message} if assistant_message else {}))

    return advance(next_state, catalog, deadline, assistant_message)
