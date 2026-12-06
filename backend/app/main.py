from datetime import date
from fastapi import Depends, FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from . import db
from .ai import invoke_explainer
from .auth import optional_user
from .config import get_settings
from .models import ExplainRequest, RecommendRequest
from .rules import evaluate
from .search import embed_query

settings = get_settings()
app = FastAPI(title="Campus Fit API", version="0.1.0", docs_url="/docs" if settings.demo_mode else None)
app.add_middleware(CORSMiddleware, allow_origins=settings.cors_origins, allow_credentials=True, allow_methods=["GET", "POST"], allow_headers=["Authorization", "Content-Type"])


@app.get("/health")
def health() -> dict:
    return {"status": "ok", "service": "campus-fit-api"}


@app.post("/api/recommend")
def recommend(request: RecommendRequest, user_sub: str | None = Depends(optional_user)) -> dict:
    try:
        benefits = db.list_active_benefits()
    except Exception as exc:
        raise HTTPException(status_code=503, detail="benefit database unavailable") from exc
    profile = request.profile.model_dump()
    results = [evaluate(benefit, profile, date.today()) for benefit in benefits]
    evidence = []
    semantic_rank = {}
    if request.query:
        try:
            evidence = db.semantic_search(embed_query(request.query))
            semantic_rank = {item["benefitSlug"]: rank for rank, item in enumerate(evidence)}
        except Exception:
            evidence = []
    order = {"eligible": 0, "needs_review": 1, "ineligible": 2}
    results.sort(key=lambda item: (order[item["status"]], semantic_rank.get(item["id"], 999)))
    if user_sub:
        db.save_profile(user_sub, profile)
    return {"results": results, "evidence": evidence, "source": "rds-pgvector", "saved": bool(user_sub)}


@app.post("/api/ai/explain")
def explain(request: ExplainRequest, _: str | None = Depends(optional_user)) -> dict:
    if len(str(request.model_dump())) > 20_000:
        raise HTTPException(status_code=413, detail="payload too large")
    try:
        return invoke_explainer(request.model_dump())
    except Exception as exc:
        raise HTTPException(status_code=502, detail="AI explanation unavailable") from exc
