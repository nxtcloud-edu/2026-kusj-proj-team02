from fastapi import APIRouter, Depends, HTTPException

from .auth import optional_user
from .schemas import ConversationRequest, ExplainRequest, RecommendRequest
from ..services.ai_explanation import invoke_explainer
from ..services.recommendations import conversation_step, recommend_benefits

router = APIRouter()


@router.get("/health")
def health() -> dict:
    return {"status": "ok", "service": "dondream-api"}


@router.post("/api/recommend")
def recommend(request: RecommendRequest, user_sub: str | None = Depends(optional_user)) -> dict:
    try:
        return recommend_benefits(request.profile.model_dump(), request.query, user_sub,
                                  sort=request.sort, filters=request.filters.model_dump())
    except ConnectionError as exc:
        raise HTTPException(status_code=503, detail="benefit database unavailable") from exc


@router.post("/api/recommend/step")
def next_step(request: ConversationRequest, _: str | None = Depends(optional_user)) -> dict:
    try:
        return conversation_step(request.profile.model_dump(exclude_unset=True), request.query,
                                 sort=request.sort, filters=request.filters.model_dump())
    except ConnectionError as exc:
        raise HTTPException(status_code=503, detail="benefit database unavailable") from exc


@router.post("/api/ai/explain")
def explain(request: ExplainRequest, _: str | None = Depends(optional_user)) -> dict:
    if len(str(request.model_dump())) > 20_000:
        raise HTTPException(status_code=413, detail="payload too large")
    try:
        ranked = recommend_benefits(request.profile.model_dump(), request.query, None)
    except ConnectionError as exc:
        raise HTTPException(status_code=503, detail="benefit database unavailable") from exc
    ids = {row["id"] for row in request.results if isinstance(row.get("id"), str)}
    selected = [row for row in ranked["results"] if row["id"] in ids]
    if not selected or len(selected) != len(ids) or any(not isinstance(row.get("id"), str) for row in request.results):
        raise HTTPException(status_code=422, detail="unknown benefit id")
    fields = ("id", "name", "status", "periodState", "reasons", "recommendationScore", "scoreBreakdown", "officialUrl")
    hits = [{key: hit[key] for key in ("chunkId", "benefitSlug", "sourceUrl", "excerpt", "score")}
            for hit in ranked["evidence"] if hit["benefitSlug"] in ids]
    try:
        return invoke_explainer({"results": [{key: row[key] for key in fields} for row in selected],
                                 "searchStatus": ranked["searchStatus"], "evidence": hits[:6]})
    except Exception as exc:
        raise HTTPException(status_code=502, detail="AI explanation unavailable") from exc
