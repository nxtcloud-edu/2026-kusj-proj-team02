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
    incomeBracket: Annotated[int, Field(ge=1, le=10)] | Literal["unknown", "가", "나", "다", "라", "마"] = "unknown"
    gradeScore: Annotated[int, Field(ge=0, le=100)] | Literal["unknown"] = "unknown"
    housing: Literal["withParents", "separateRent", "other", "unknown"] = "unknown"
    ownsHome: bool | Literal["unknown"] = "unknown"
    participatingRegion: bool | Literal["unknown"] = "unknown"


class RecommendRequest(BaseModel):
    sort: Literal["recommended", "deadline", "verified"] = "recommended"
    filters: ResultFilters = Field(default_factory=ResultFilters)
    profile: Profile
    query: str = Field(default="", max_length=300)


class EducationOption(BaseModel):
    id: str = Field(min_length=1, max_length=80)
    name: str = Field(min_length=1, max_length=120)


class EducationSearchResponse(BaseModel):
    results: list[EducationOption] = Field(max_length=20)


class BenefitReference(BaseModel):
    model_config = {"extra": "allow"}  # Existing clients can include the displayed fields.
    id: str = Field(min_length=1)


class ExplainRequest(BaseModel):
    query: str = Field(default="", max_length=300)
    profile: Profile
    results: list[BenefitReference] = Field(min_length=1, max_length=10)
    evidence: list[dict[str, Any]] = Field(default_factory=list, max_length=6)
    regionScope: Literal["national", "seoul", "sejong", "both"] = "national"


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
    guide: dict[str, Any] = Field(default_factory=dict)
    sourceNote: str = ""
    regions: list[Literal["national", "seoul", "sejong"]] = Field(default_factory=lambda: ["national"])


class ConversationProfile(Profile):
    """Omitted optional fields are unanswered; explicit unknown means skip."""
    model_config = {"extra": "forbid", "strict": True}
    age: int = Field(ge=14, le=100)
    studentStatus: Literal["enrolled", "new", "leave", "graduated", "unknown"]
    citizenship: Literal["KR", "other", "unknown"]
    incomeBracket: Annotated[int, Field(ge=1, le=10)] | Literal["unknown", "가", "나", "다", "라", "마"] = "unknown"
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
    field: Literal["majorId","yearLevel","majorTrack","additionalMajor","query", "studentStatus", "age", "citizenship", "incomeBracket", "gradeScore", "housing", "ownsHome", "participatingRegion"]
    prompt: str
    benefitCount: int = Field(ge=0)
    canSkip: bool
    suggestedReplies: list[SuggestedReply] = Field(default_factory=list, max_length=5)


class AnswerBlock(BaseModel):
    type: Literal["validation", "hint", "overview", "eligibility", "benefit", "documents", "application", "compare", "results", "empty", "notice"]
    title: str
    lines: list[str]


class OfficialCard(BaseModel):
    resultGroup: str | None = None
    periodState: Literal["open","upcoming"] | None = None
    relatedSources: list[dict[str,str]] | None = None
    id: str
    area: str | None = None
    name: str
    provider: str
    url: str
    checked: str
    source: Literal["gov24", "bokjiro", "local", "youth", "lh"]
    summary: str | None = None
    check: str | None = None
    target: str | None = None
    criteria: str | None = None
    benefit: str | None = None
    method: str | None = None
    documents: str | None = None
    forms: str | None = None
    notice: str | None = None
    period: str | None = None


class WatchRequest(BaseModel):
    ids: list[Annotated[str, Field(max_length=100)]] = Field(default_factory=list, max_length=60)
    tags: list[Annotated[str, Field(max_length=30)]] = Field(default_factory=list, max_length=12)


class Paragraph(BaseModel):
    text: str
    sourceIds: list[str]


class Source(BaseModel):
    id: str
    name: str
    url: str


class Research(BaseModel):
    coverage: Literal["complete","partial","missing"] | None = None
    documents: dict[str,int] | None = None
    canResearchMore: bool = False
    blockedTerm: str | None = None
    closedNotice: dict[str,str] | None = None
    requested: list[str]
    missing: list[str]
    outsideRegion: bool
    sources: int
    web: Literal["not_requested","disabled","unavailable","ok","empty"]


class ChatTurn(BaseModel):
    research: Research | None = None
    subject: str | None = None
    searchSummary: dict | None = None
    evidenceStatus: str | None = None
    programs: list[dict] | None = None
    relatedBenefits: list[str] | None = None
    alternatives: list[str] | None = None
    matchReasons: dict[str,list[str]] | None = None
    missingConditions: dict[str,list[str]] | None = None
    programHistory: dict[str,list[dict]] | None = None
    nextOpportunity: dict[str,dict] | None = None
    secondaryTopic: str | None = None
    secondary: list[dict] | None = None
    topicRelation: str | None = None
    resultGroups: dict[str, list[str]] | None = None
    searchConstraints: list[str] | None = None
    searchStatus: str | None = None
    evidence: list[dict] | None = None
    components: list[dict] | None = None
    suggestedActions: list[str] | None = None
    generated: bool | None = None
    paragraphs: list[Paragraph] | None = None
    sources: list[Source] | None = None
    actions: list[str] | None = None
    watchIds: list[str] | None = None
    scholarships: list[dict] | None = None
    official: list[OfficialCard] | None = None
    blocks: list[AnswerBlock] | None = None
    kind: Literal["question", "confirm", "results", "message", "fallback"]
    state: ChatState
    message: str
    assistantMessage: str | None = Field(default=None, max_length=240)
    question: ChatQuestion | None = None
    proposal: ChatState | None = None
    recommendation: Recommendation | None = None
    references: list[RankedBenefit] | None = None
    retryAfter: int | None = None
    failure: Literal["provider", "invalid_response","rate_limit","unavailable"] | None = None
