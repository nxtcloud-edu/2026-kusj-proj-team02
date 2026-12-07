from typing import Annotated, Any, Literal
from pydantic import BaseModel, Field


class Profile(BaseModel):
    studentStatus: str
    age: int = Field(ge=14, le=100)
    citizenship: str
    incomeBracket: int | Literal["unknown"] = "unknown"
    gradeScore: int | Literal["unknown"] = "unknown"
    housing: str = "unknown"
    ownsHome: bool | Literal["unknown"] = "unknown"
    participatingRegion: bool | Literal["unknown"] = "unknown"


class ResultFilters(BaseModel):
    model_config = {"extra": "forbid"}
    status: Literal["eligible", "needs_review", "ineligible"] | None = None
    category: str | None = None
    provider: str | None = None
    periodState: Literal["open", "upcoming", "closed"] | None = None


class RecommendRequest(BaseModel):
    sort: Literal["recommended", "deadline", "verified"] = "recommended"
    filters: ResultFilters = Field(default_factory=ResultFilters)
    profile: Profile
    query: str = Field(default="", max_length=300)


class ExplainRequest(BaseModel):
    query: str = Field(default="", max_length=300)
    profile: Profile
    results: list[dict[str, Any]] = Field(min_length=1, max_length=10)
    evidence: list[dict[str, Any]] = Field(default_factory=list, max_length=6)


class BenefitRecord(BaseModel):
    id: str
    name: str
    provider: str
    category: str
    summary: str
    benefit: str
    period: dict[str, Any]
    verifiedAt: str
    officialUrl: str
    applyUrl: str
    documents: list[str]
    rules: list[dict[str, Any]]
    manualChecks: list[str] = Field(default_factory=list)
    sourceNote: str = ""


class ConversationProfile(Profile):
    """Omitted optional fields are unanswered; explicit unknown means skip."""
    model_config = {"extra": "forbid", "strict": True}
    age: int = Field(ge=14, le=100)
    studentStatus: Literal["enrolled", "new", "leave", "graduated", "unknown"]
    citizenship: Literal["KR", "other", "unknown"]
    incomeBracket: Annotated[int, Field(ge=1, le=10)] | Literal["unknown"] = "unknown"
    gradeScore: Annotated[int, Field(ge=0, le=100)] | Literal["unknown"] = "unknown"
    housing: Literal["withParents", "separateRent", "other", "unknown"] = "unknown"


class ConversationRequest(RecommendRequest):
    profile: ConversationProfile
