from fastapi import APIRouter, Depends, HTTPException

from .auth import optional_user
from .schemas import (
    ConversationRequest, ConversationTurn, ErrorDetail, ExplainRequest, Explanation,
    Health, InvalidRequest, Recommendation, RecommendRequest,
)
from ..services.ai_explanation import invoke_explainer
from ..services.recommendations import conversation_step, recommend_benefits
from ..domain.conversation import ChatRequest
from ..services.conversation import chat
from .schemas import ChatTurn

router = APIRouter()
READ_ERRORS = {
    401: {"model": ErrorDetail, "description": "Invalid bearer token"},
    503: {"model": ErrorDetail, "description": "Benefit catalog unavailable"},
}


@router.get("/health", response_model=Health)
def health() -> dict:
    return {"status": "ok", "service": "dondream-api"}


@router.post("/api/chat", response_model=ChatTurn, response_model_exclude_none=True,
             responses=READ_ERRORS, operation_id="chatTurn")
def chat_turn(request: ChatRequest, _: str | None = Depends(optional_user)) -> dict:
    try:
        return chat(request)
    except ConnectionError as exc:
        raise HTTPException(status_code=503, detail="benefit database unavailable") from exc


@router.post("/api/recommend", response_model=Recommendation, response_model_exclude_unset=True, responses=READ_ERRORS)
def recommend(request: RecommendRequest, _: str | None = Depends(optional_user)) -> dict:
    try:
        return recommend_benefits(request.profile.model_dump(), request.query,
                                  sort=request.sort, filters=request.filters.model_dump())
    except ConnectionError as exc:
        raise HTTPException(status_code=503, detail="benefit database unavailable") from exc


@router.post("/api/recommend/step", response_model=ConversationTurn, response_model_exclude_unset=True, responses=READ_ERRORS)
def next_step(request: ConversationRequest, _: str | None = Depends(optional_user)) -> dict:
    try:
        return conversation_step(request.profile.model_dump(exclude_unset=True), request.query,
                                 sort=request.sort, filters=request.filters.model_dump())
    except ConnectionError as exc:
        raise HTTPException(status_code=503, detail="benefit database unavailable") from exc


@router.post("/api/ai/explain", response_model=Explanation, response_model_exclude_unset=True, responses={
    **READ_ERRORS,
    422: {"model": ErrorDetail | InvalidRequest, "description": "Invalid request or unknown benefit id"},
    413: {"model": ErrorDetail, "description": "Explanation request too large"},
    502: {"model": ErrorDetail, "description": "Explanation provider unavailable"},
})
def explain(request: ExplainRequest, _: str | None = Depends(optional_user)) -> dict:
    if len(str(request.model_dump())) > 20_000:
        raise HTTPException(status_code=413, detail="payload too large")
    try:
        ranked = recommend_benefits(request.profile.model_dump(), request.query)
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
