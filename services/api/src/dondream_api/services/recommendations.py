import re
from collections import Counter
from datetime import date

from ..core.config import get_settings
from ..domain.ranking import score_result, sort_key
from ..domain.eligibility import evaluate
from ..repositories import mysql
from .embeddings import embed_query
from . import constraints
from .region_scope import SUPPORTED_REGION_SCOPES

SCOPE_REGIONS = {
    "national": set(),
    "seoul": {"seoul"},
    "sejong": {"sejong"},
    "both": {"seoul", "sejong"},
}


def load_catalog() -> list[dict]:
    try:
        return mysql.list_active_benefits()
    except Exception as exc:
        raise ConnectionError("benefit database unavailable") from exc


def catalog_for_scope(catalog: list[dict], region_scope: str | None) -> list[dict]:
    """Keep nationwide records and records named in the resolved question scope."""
    scope = region_scope if region_scope in SUPPORTED_REGION_SCOPES else "national"
    selected = SCOPE_REGIONS[scope]
    visible = []
    for benefit in catalog:
        regions = benefit.get("regions") or ["national"]
        if "national" in regions or selected.intersection(regions):
            visible.append(benefit)
    return visible


def compact(text: str) -> str:
    return re.sub(r"[^가-힣a-z0-9]", "", text.casefold())


def named_benefits(catalog: list[dict], text: str) -> list[dict]:
    term = compact(text)
    names = {
        "national-scholarship-1": ["국가장학금", "국장"], "national-work-study": ["국가근로", "근로장학금"],
        "k-pass": ["케이패스"], "ku-office": ["오피스", "office"],
        "apple-education": ["애플", "맥북", "아이패드", "apple"], "seoul-climate": ["기후동행"],
        "sejong-books": ["세종책문화센터"], "youth-rent-2026": ["청년월세"],
    }
    return [row for row in catalog if any(compact(name) in term for name in
            [row["name"], *names.get(row["id"], [])])]


def candidates(catalog: list[dict], query: str) -> list[dict]:
    excluded = constraints.exclusions(query)
    if excluded:
        catalog = [row for row in catalog if constraints.allowed(row, {"excludedTerms": excluded})]
        query = re.split("말고|아니라|대신|빼고|제외", query)[-1]
    term = compact(query)
    if not term or re.fullmatch(r"(서울|세종|전국|지역|전체|모든|청년|대학생|지원금?|혜택|추천|사업|알려줘|찾기|보여줘|둘러보기|받을수있는|에서|의|을|를|좀|해줘)+", term):
        return catalog
    named = named_benefits(catalog, term)
    if named:
        return named
    subject = term.replace("통학비", "통학")
    matches = [row for row in catalog if any(compact(word) in subject for word in
               [row["category"], *row.get("guide", {}).get("aliases", [])])]
    if matches:
        return matches
    # Avoid generic strings such as 지원 or 신청 broadening a specific, unknown topic.
    tokens = {word for word in re.findall(r"[가-힣a-z0-9]{2,}", query.casefold())
              if word not in {"지원", "지원금", "신청", "혜택", "서울", "세종", "청년", "대학생", "학생", "방법", "할인", "구매", "좀", "싶어", "있어", "있나요", "있을까", "궁금해", "알려줘", "찾아줘", "받을", "가능한"}}
    return [row for row in catalog if any(word in compact(row["name"] + row["summary"]) for word in tokens)]


def rank_results(results: list[dict], query: str, today: date, sort="recommended", filters=None) -> dict:
    query = query.strip()
    evidence = []
    search_status = "not_requested"
    if query:
        try:
            evidence = mysql.semantic_search(embed_query(query))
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
        "searchStatus": search_status, "source": "rds-mysql", "saved": False,
    }


def education_search_context(education: dict | None) -> str:
    education = education or {}
    parts = []
    if education.get("universityName"):
        parts.append(f"대학교 {education['universityName']}")
    if education.get("majorName"):
        parts.append(f"학과 {education['majorName']}")
    year_level = education.get("yearLevel")
    if type(year_level) is int:
        parts.append(f"{year_level}학년")
    admission_year = education.get("admissionYear")
    if type(admission_year) is int:
        parts.append(f"{admission_year}년 입학")
    return " ".join(parts)


def recommend_benefits(profile: dict, query: str, today: date | None = None, *,
                      sort="recommended", filters=None, catalog: list[dict] | None = None,
                      search_context: str = "", region_scope: str | None = None) -> dict:
    stamp = today or date.today()
    records = catalog_for_scope(load_catalog() if catalog is None else catalog, region_scope)
    results = [evaluate(item, profile, stamp) for item in candidates(records, query)]
    return rank_results(results, " ".join(v for v in (query, search_context) if v), stamp, sort, filters)



# Stable tie order when several fields affect the same number of programs.
QUESTIONS = {
    "incomeBracket": "학자금 지원구간은 몇 구간인가요?",
    "gradeScore": "직전 학기 백분위 점수는 몇 점인가요?",
    "participatingRegion": "주민등록 주소지가 K-패스 참여 지역인가요?",
    "housing": "현재 어떤 형태로 거주하나요?",
    "ownsHome": "본인 명의의 주택이 있나요?",
}


def conversation_questions(profile: dict, today: date | None = None, *,
                           catalog: list[dict] | None = None, region_scope: str | None = None) -> list[dict]:
    stamp = today or date.today()
    records = catalog_for_scope(load_catalog() if catalog is None else catalog, region_scope)
    results = [evaluate(item, profile, stamp) for item in records]
    return _questions_from_results(profile, results)


def _questions_from_results(profile: dict, results: list[dict]) -> list[dict]:
    needed = Counter()
    for item in results:
        if item["status"] == "ineligible":
            continue
        fields = {rule["field"] for rule in item["rules"]}
        needed.update(fields.difference(profile).intersection(QUESTIONS))

    return [
        {
            "field": field,
            "prompt": QUESTIONS[field],
            "benefitCount": needed[field],
            "canSkip": True,
        }
        for field in sorted(QUESTIONS, key=lambda key: -needed[key]) if field in needed
    ]


def conversation_step(profile: dict, query: str, today: date | None = None, *,
                      sort="recommended", filters=None, catalog: list[dict] | None = None,
                      search_context: str = "", region_scope: str | None = None, questions_only=False) -> dict:
    stamp = today or date.today()
    catalog = catalog_for_scope(load_catalog() if catalog is None else catalog, region_scope)
    results = [evaluate(item, profile, stamp) for item in candidates(catalog, query)]
    relevant = [item for item in results if all(not (filters or {}).get(k) or item[k] == filters[k]
                for k in ("provider", "category", "periodState"))]
    questions = _questions_from_results(profile, relevant)
    if questions:
        return {"stage": "question", "question": questions[0]}

    if questions_only:
        return {}
    return {"stage": "results", **rank_results(results, " ".join(v for v in (query, search_context) if v), stamp, sort, filters)}
