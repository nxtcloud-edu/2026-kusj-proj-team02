from datetime import date

from ..domain.eligibility import evaluate
from ..repositories import postgres
from .embeddings import embed_query


def recommend_benefits(profile: dict, query: str, user_sub: str | None, today: date | None = None) -> dict:
    try:
        benefits = postgres.list_active_benefits()
    except Exception as exc:
        raise ConnectionError("benefit database unavailable") from exc

    results = [evaluate(benefit, profile, today or date.today()) for benefit in benefits]
    evidence = []
    semantic_rank: dict[str, int] = {}
    if query:
        try:
            evidence = postgres.semantic_search(embed_query(query))
            semantic_rank = {item["benefitSlug"]: rank for rank, item in enumerate(evidence)}
        except Exception:
            evidence = []

    order = {"eligible": 0, "needs_review": 1, "ineligible": 2}
    results.sort(key=lambda item: (order[item["status"]], semantic_rank.get(item["id"], 999)))
    if user_sub:
        postgres.save_profile(user_sub, profile)

    return {
        "results": results,
        "evidence": evidence,
        "source": "rds-pgvector",
        "saved": bool(user_sub),
    }
