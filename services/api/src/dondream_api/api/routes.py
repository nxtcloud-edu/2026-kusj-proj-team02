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
        return recommend_benefits(request.profile.model_dump(), request.query, user_sub)
    except ConnectionError as exc:
        raise HTTPException(status_code=503, detail="benefit database unavailable") from exc


@router.post("/api/recommend/step")
def next_step(request: ConversationRequest, _: str | None = Depends(optional_user)) -> dict:
    try:
        return conversation_step(request.profile.model_dump(exclude_unset=True), request.query)
    except ConnectionError as exc:
        raise HTTPException(status_code=503, detail="benefit database unavailable") from exc


@router.post("/api/ai/explain")
def explain(request: ExplainRequest, _: str | None = Depends(optional_user)) -> dict:
    if len(str(request.model_dump())) > 20_000:
        raise HTTPException(status_code=413, detail="payload too large")
    try:
        return invoke_explainer(request.model_dump())
    except Exception as exc:
        raise HTTPException(status_code=502, detail="AI explanation unavailable") from exc
