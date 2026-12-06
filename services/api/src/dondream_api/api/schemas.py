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


class RecommendRequest(BaseModel):
    profile: Profile
    query: str = Field(default="", max_length=300)


class ExplainRequest(BaseModel):
    profile: dict[str, Any]
    results: list[dict[str, Any]] = Field(max_length=10)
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
