from collections import Counter
from datetime import date

from ..core.config import get_settings
from ..domain.ranking import score_result, sort_key
from ..domain.eligibility import evaluate
from ..repositories import postgres
from .embeddings import embed_query


def load_catalog() -> list[dict]:
    try:
        return postgres.list_active_benefits()
    except Exception as exc:
        raise ConnectionError("benefit database unavailable") from exc


def rank_results(results: list[dict], query: str, today: date, sort="recommended", filters=None) -> dict:
    query = query.strip()
    evidence = []
    search_status = "not_requested"
    if query:
        try:
            evidence = postgres.semantic_search(embed_query(query))
            search_status = "ok" if evidence else "empty"
        except Exception:
            search_status = "unavailable"

    similarities = {}
    for hit in evidence:
        slug = hit["benefitSlug"]
        similarities[slug] = max(similarities.get(slug, 0), hit["score"])
    filters = {k: v for k, v in (filters or {}).items() if v is not None}
    ranked = [
        score_result(item, similarities.get(item["id"], 0) if query and search_status != "unavailable" else None,
                     today, get_settings())
        for item in results if all(item[key] == value for key, value in filters.items())
    ]
    ranked.sort(key=lambda item: sort_key(item, sort))
    visible = {item["id"] for item in ranked}
    return {
        "results": ranked, "evidence": [hit for hit in evidence if hit["benefitSlug"] in visible],
        "totalCount": len(results), "count": len(ranked), "sort": sort, "filters": filters,
        "searchStatus": search_status, "source": "rds-pgvector", "saved": False,
    }


def recommend_benefits(profile: dict, query: str, user_sub: str | None, today: date | None = None, *,
                      sort="recommended", filters=None) -> dict:
    stamp = today or date.today()
    results = [evaluate(item, profile, stamp) for item in load_catalog()]
    response = rank_results(results, query, stamp, sort, filters)
    if user_sub:
        postgres.save_profile(user_sub, profile)
        response["saved"] = True
    return response


# Stable tie order when several fields affect the same number of programs.
QUESTIONS = {
    "incomeBracket": "학자금 지원구간은 몇 구간인가요?",
    "gradeScore": "직전 학기 백분위 점수는 몇 점인가요?",
    "participatingRegion": "주민등록 주소지가 K-패스 참여 지역인가요?",
    "housing": "현재 어떤 형태로 거주하나요?",
    "ownsHome": "본인 명의의 주택이 있나요?",
}


def conversation_step(profile: dict, query: str, today: date | None = None, *,
                      sort="recommended", filters=None) -> dict:
    stamp = today or date.today()
    results = [evaluate(item, profile, stamp) for item in load_catalog()]
    needed = Counter()
    for item in results:
        if item["status"] == "ineligible":
            continue
        fields = {rule["field"] for rule in item["rules"]}
        needed.update(fields.difference(profile).intersection(QUESTIONS))

    if needed:
        field = max((key for key in QUESTIONS if key in needed), key=needed.get)
        return {
            "stage": "question",
            "question": {
                "field": field,
                "prompt": QUESTIONS[field],
                "benefitCount": needed[field],
                "canSkip": True,
            },
        }

    return {"stage": "results", **rank_results(results, query, stamp, sort, filters)}
