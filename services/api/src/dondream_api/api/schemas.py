from datetime import datetime
from uuid import UUID
from typing import Annotated, Any, Literal
from pydantic import BaseModel, Field
from ..domain.conversation import ChatState, ResultFilters


class Profile(BaseModel):
    model_config = {"extra": "forbid", "strict": True}

    studentStatus: Literal["enrolled", "new", "leave", "graduated", "unknown"]
    age: int = Field(ge=14, le=100)
    citizenship: Literal["KR", "other", "unknown"]
    incomeBracket: Annotated[int, Field(ge=1, le=10)] | Literal["unknown"] = "unknown"
    gradeScore: Annotated[int, Field(ge=0, le=100)] | Literal["unknown"] = "unknown"
    housing: Literal["withParents", "separateRent", "other", "unknown"] = "unknown"
    ownsHome: bool | Literal["unknown"] = "unknown"
    participatingRegion: bool | Literal["unknown"] = "unknown"


class RecommendRequest(BaseModel):
    sort: Literal["recommended", "deadline", "verified"] = "recommended"
    filters: ResultFilters = Field(default_factory=ResultFilters)
    profile: Profile
    query: str = Field(default="", max_length=300)


class BenefitReference(BaseModel):
    model_config = {"extra": "allow"}  # Existing clients can include the displayed fields.
    id: str = Field(min_length=1)


class ExplainRequest(BaseModel):
    query: str = Field(default="", max_length=300)
    profile: Profile
    results: list[BenefitReference] = Field(min_length=1, max_length=10)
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


class Reason(BaseModel):
    tone: Literal["pass", "fail", "pending"]
    text: str


class RankedBenefit(BenefitRecord):
    status: Literal["eligible", "needs_review", "ineligible"]
    periodState: Literal["open", "upcoming", "closed"]
    reasons: list[Reason]
    recommendationScore: float = Field(ge=0, le=100)
    scoreBreakdown: dict[str, float]


class OfficialEvidence(BaseModel):
    benefitSlug: str
    chunkId: UUID
    sourceUrl: str
    title: str
    excerpt: str
    fetchedAt: datetime
    score: float = Field(ge=0, le=1)


class Recommendation(BaseModel):
    results: list[RankedBenefit]
    evidence: list[OfficialEvidence]
    count: int = Field(ge=0)
    totalCount: int = Field(ge=0)
    sort: Literal["recommended", "deadline", "verified"]
    filters: ResultFilters
    searchStatus: Literal["not_requested", "empty", "unavailable", "ok"]
    source: Literal["rds-mysql"]
    saved: Literal[False]


class FollowupQuestion(BaseModel):
    field: Literal["incomeBracket", "gradeScore", "housing", "ownsHome", "participatingRegion"]
    prompt: str
    benefitCount: int = Field(gt=0)
    canSkip: bool


class QuestionTurn(BaseModel):
    stage: Literal["question"]
    question: FollowupQuestion


class ResultTurn(Recommendation):
    stage: Literal["results"]


ConversationTurn = Annotated[QuestionTurn | ResultTurn, Field(discriminator="stage")]


class Explanation(BaseModel):
    explanation: str
    model: str | None = None


class Health(BaseModel):
    status: Literal["ok"]
    service: Literal["dondream-api"]


class ErrorDetail(BaseModel):
    detail: str


class InvalidField(BaseModel):
    loc: list[str | int]
    msg: str
    type: str


class InvalidRequest(BaseModel):
    detail: list[InvalidField]


class SuggestedReply(BaseModel):
    label: str = Field(min_length=1, max_length=32)
    text: str = Field(min_length=1, max_length=120)


class ChatQuestion(BaseModel):
    field: Literal["studentStatus", "age", "citizenship", "incomeBracket", "gradeScore", "housing", "ownsHome", "participatingRegion"]
    prompt: str
    benefitCount: int = Field(ge=0)
    canSkip: bool
    suggestedReplies: list[SuggestedReply] = Field(default_factory=list, max_length=5)


class ChatTurn(BaseModel):
    kind: Literal["question", "confirm", "results", "message", "fallback"]
    state: ChatState
    message: str
    question: ChatQuestion | None = None
    proposal: ChatState | None = None
    recommendation: Recommendation | None = None
