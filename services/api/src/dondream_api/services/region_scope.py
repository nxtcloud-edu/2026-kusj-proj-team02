"""Resolve supported benefit regions from explicit user question text."""
import re

SUPPORTED_REGION_SCOPES = frozenset({"national", "seoul", "sejong", "both"})

_CITY_PATTERNS = {
    "seoul": re.compile(r"서울(?:특별시|시)?"),
    "sejong": re.compile(r"세종(?:특별자치시|시)?"),
}
_NATIONAL_PATTERNS = ("전국", "지역 상관없이", "지역상관없이", "어디서나")
_PREFERENCES = (
    ("seoul", "sejong", re.compile(r"서울(?:특별시|시)?.{0,12}(?:말고|아니라|제외|빼고).{0,12}세종(?:특별자치시|시)?")),
    ("sejong", "seoul", re.compile(r"세종(?:특별자치시|시)?.{0,12}(?:말고|아니라|제외|빼고).{0,12}서울(?:특별시|시)?")),
)


def detect_region_scope(text: str) -> str | None:
    """Return a scope only when the text explicitly names a supported region."""
    normalized = re.sub(r"\s+", " ", text.casefold()).strip()
    if not normalized:
        return None
    if any(token in normalized for token in _NATIONAL_PATTERNS):
        return "national"
    for _, preferred, pattern in _PREFERENCES:
        if pattern.search(normalized):
            return preferred
    mentioned = {scope for scope, pattern in _CITY_PATTERNS.items() if pattern.search(normalized)}
    if len(mentioned) == 2:
        return "both"
    return next(iter(mentioned), None)


def resolve_region_scope(
    *, message: str = "", query: str = "", current: str | None = None,
) -> str:
    """Use the latest explicit text; otherwise retain the previous server decision."""
    for text in (message, query):
        scope = detect_region_scope(text)
        if scope is not None:
            return scope
    return current if current in SUPPORTED_REGION_SCOPES else "national"
