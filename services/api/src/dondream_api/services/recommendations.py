from collections import Counter
from datetime import date

from ..domain.eligibility import evaluate
from ..repositories import postgres
from .embeddings import embed_query


def load_catalog() -> list[dict]:
    try:
        return postgres.list_active_benefits()
    except Exception as exc:
        raise ConnectionError("benefit database unavailable") from exc


def rank_results(results: list[dict], query: str) -> dict:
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

    return {
        "results": results,
        "evidence": evidence,
        "source": "rds-pgvector",
        "saved": False,
    }


def recommend_benefits(profile: dict, query: str, user_sub: str | None, today: date | None = None) -> dict:
    stamp = today or date.today()
    results = [evaluate(item, profile, stamp) for item in load_catalog()]
    response = rank_results(results, query)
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


def conversation_step(profile: dict, query: str, today: date | None = None) -> dict:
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

    return {"stage": "results", **rank_results(results, query)}
