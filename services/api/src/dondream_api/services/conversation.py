"""Stateless conversation controller. Models propose; this code executes."""
from ..domain.conversation import ChatRequest, ChatState, TurnIntent
from .ai_explanation import invoke_explainer
from .recommendations import conversation_step, load_catalog, recommend_benefits

BASIC_QUESTIONS = {
    "studentStatus": "현재 학적을 알려주세요.",
    "age": "만 나이는 몇 세인가요?",
    "citizenship": "국적을 알려주세요.",
}
HELP = "지원금·혜택 추천, 조건 수정, 결과 필터·정렬, 혜택의 판정 이유와 공식 신청 안내를 도와드려요."


def output(state: ChatState, kind: str, message: str, **extra) -> dict:
    return {"state": state.model_dump(exclude_none=True), "kind": kind, "message": message, **extra}


def advance(state: ChatState, catalog: list[dict] | None = None) -> dict:
    profile = state.profile.model_dump(exclude_none=True)
    for field, prompt in BASIC_QUESTIONS.items():
        if field not in profile:
            return output(state, "question", prompt, question={
                "field": field, "prompt": prompt, "canSkip": field != "age", "benefitCount": 0,
            })
    step = conversation_step(profile, state.query, sort=state.sort, filters=state.filters.model_dump(), catalog=catalog)
    if step["stage"] == "question":
        return output(state, "question", step["question"]["prompt"], question=step["question"])
    return output(state, "results", "확인한 조건으로 혜택을 비교했어요.", recommendation=step)


def chat(request: ChatRequest) -> dict:
    state = request.state
    # Explicit UI confirmation/selection is ordinary user input, never a model permission.
    # No writes or privileged operations exist on this endpoint.
    if request.action in ("confirm", "continue"):
        return advance(state)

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
        })
        intent = TurnIntent.model_validate(response["intent"])
        patch = intent.profile.model_dump(exclude_none=True)
        # Each extracted condition must cite this user's message. Confirmation follows.
        if any(not intent.quotes.get(key, "").strip() or intent.quotes[key] not in request.message for key in patch):
            raise ValueError("ungrounded profile patch")
    except Exception:
        # Never show model text, provider exceptions, or raw payloads to the user/logs.
        return output(state, "fallback", "자연어 이해를 사용할 수 없어요. 선택형 입력으로 계속하거나 다시 시도해 주세요.", question=question)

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
            return advance(state, catalog)
        ranked = recommend_benefits(current, state.query, catalog=catalog)
        selected = [row for row in ranked["results"] if row["id"] == intent.benefitId]
        if not selected:
            return output(state, "message", "현재 공고를 확인할 수 없어요. 다시 추천을 요청해 주세요.")
        # Render authoritative reasons directly; never let model prose contradict them.
        row = selected[0]
        message = row["name"] + "의 판정 근거예요. " + " ".join(reason["text"] for reason in row["reasons"])
        ranked.update(results=selected, count=1, evidence=[hit for hit in ranked["evidence"] if hit["benefitSlug"] == row["id"]])
        return output(state, "results", message, recommendation=ranked)
    return advance(next_state, catalog)
