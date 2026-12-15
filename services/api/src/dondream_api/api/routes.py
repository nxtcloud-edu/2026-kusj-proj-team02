import asyncio
import json

from fastapi import APIRouter, HTTPException, Query, Request
from fastapi.responses import StreamingResponse

from .schemas import (
    ConversationRequest, ConversationTurn, EducationSearchResponse, ErrorDetail,
    ExplainRequest, Explanation, Health, InvalidRequest, Recommendation, RecommendRequest,
)
from ..services.official_search import official_search
from ..services.ai_explanation import invoke_explainer
from ..services.education_lookup import EducationLookupUnavailable, search_majors
from ..services.recommendations import conversation_step, recommend_benefits
from ..services.region_scope import resolve_region_scope
from ..domain.conversation import ChatRequest
from ..services.counseling import answer_turn
from .schemas import ChatTurn, WatchRequest
from ..services.scholarships import updates

router = APIRouter()
READ_ERRORS = {
    503: {"model": ErrorDetail, "description": "Benefit catalog unavailable"},
}


@router.get("/api/scholarships/{key}")
def scholarship(key: str):
    try:
        cards = updates([key], [])
    except ConnectionError as exc:
        raise HTTPException(503, "school database unavailable") from exc
    if not cards:
        raise HTTPException(404, "등록된 공고가 없습니다.")
    return cards[0]


@router.post("/api/scholarships/updates")
def watch(request: WatchRequest):
    try:
        return {"items": updates(request.ids, request.tags)}
    except ConnectionError as exc:
        raise HTTPException(503, "school database unavailable") from exc


@router.get("/api/official")
def official(topic: str = Query(min_length=2, max_length=8),
             scope: str = Query(default="national", pattern="^(national|seoul|sejong|both)$")) -> dict:
    return official_search(topic, scope)


@router.get("/health", response_model=Health)
def health() -> dict:
    return {"status": "ok", "service": "dondream-api"}


@router.post("/api/chat", response_model=ChatTurn, response_model_exclude_none=True,
             responses=READ_ERRORS, operation_id="chatTurn")
def chat_turn(request: ChatRequest, http: Request) -> dict:
    if "application/x-ndjson" in http.headers.get("accept",""):
        return StreamingResponse(chat_events(request), media_type="application/x-ndjson",
                                 headers={"Cache-Control":"no-store","X-Accel-Buffering":"no"})
    try:
        return answer_turn(request)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except ConnectionError as exc:
        raise HTTPException(status_code=503, detail="benefit database unavailable") from exc


async def chat_events(request):
    loop = asyncio.get_running_loop()
    queue = asyncio.Queue()

    def send(event):
        loop.call_soon_threadsafe(queue.put_nowait, event)

    def compute():
        try:
            result = answer_turn(request, lambda stage: send({"stage":stage}))
            turn = ChatTurn.model_validate(result)
            send({"turn":turn.model_dump(mode="json",exclude_none=True)})
        except ConnectionError:
            send({"error":503})
        except ValueError:
            send({"error":422})
        except Exception:
            send({"error":500})

    worker = asyncio.create_task(asyncio.to_thread(compute))
    try:
        while True:
            event = await queue.get()
            yield json.dumps(event,ensure_ascii=False)+"\n"
            if "stage" not in event:
                break
    finally:
        worker.cancel()


@router.get("/api/education/majors", response_model=EducationSearchResponse, responses={
    503: {"model": ErrorDetail, "description": "Official education lookup unavailable"},
})
def majors(q: str = Query(min_length=2, max_length=80)) -> dict:
    try:
        return {"results": search_majors(q)}
    except EducationLookupUnavailable as exc:
        raise HTTPException(status_code=503, detail="education lookup unavailable") from exc


@router.post("/api/recommend", response_model=Recommendation, response_model_exclude_unset=True, responses=READ_ERRORS)
def recommend(request: RecommendRequest) -> dict:
    try:
        return recommend_benefits(request.profile.model_dump(), request.query,
                                  sort=request.sort, filters=request.filters.model_dump(),
                                  region_scope=resolve_region_scope(query=request.query))
    except ConnectionError as exc:
        raise HTTPException(status_code=503, detail="benefit database unavailable") from exc


@router.post("/api/recommend/step", response_model=ConversationTurn, response_model_exclude_unset=True, responses=READ_ERRORS)
def next_step(request: ConversationRequest) -> dict:
    try:
        return conversation_step(request.profile.model_dump(exclude_unset=True), request.query,
                                 sort=request.sort, filters=request.filters.model_dump(),
                                 region_scope=resolve_region_scope(query=request.query))
    except ConnectionError as exc:
        raise HTTPException(status_code=503, detail="benefit database unavailable") from exc


@router.post("/api/ai/explain", response_model=Explanation, response_model_exclude_unset=True, responses={
    **READ_ERRORS,
    422: {"model": ErrorDetail | InvalidRequest, "description": "Invalid request or unknown benefit id"},
    413: {"model": ErrorDetail, "description": "Explanation request too large"},
    502: {"model": ErrorDetail, "description": "Explanation provider unavailable"},
})
def explain(request: ExplainRequest) -> dict:
    if len(str(request.model_dump())) > 20_000:
        raise HTTPException(status_code=413, detail="payload too large")
    try:
        ranked = recommend_benefits(
            request.profile.model_dump(), request.query,
            region_scope=resolve_region_scope(query=request.query, current=request.regionScope),
        )
    except ConnectionError as exc:
        raise HTTPException(status_code=503, detail="benefit database unavailable") from exc
    ids = {row.id for row in request.results}
    selected = [row for row in ranked["results"] if row["id"] in ids]
    if len(selected) != len(ids):
        raise HTTPException(status_code=422, detail="unknown benefit id")
    fields = ("id", "name", "status", "periodState", "reasons", "recommendationScore", "scoreBreakdown", "officialUrl")
    hits = [{key: hit[key] for key in ("chunkId", "benefitSlug", "sourceUrl", "excerpt", "score")}
            for hit in ranked["evidence"] if hit["benefitSlug"] in ids]
    try:
        return invoke_explainer({"results": [{key: row[key] for key in fields} for row in selected],
                                 "searchStatus": ranked["searchStatus"], "evidence": hits[:6]})
    except Exception as exc:
        raise HTTPException(status_code=502, detail="AI explanation unavailable") from exc
