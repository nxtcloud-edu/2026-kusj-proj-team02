"""Typed, untrusted conversation inputs. No model output grants authority."""
from typing import Annotated, Literal

from pydantic import BaseModel, Field, model_validator


class DraftProfile(BaseModel):
    model_config = {"extra": "forbid", "strict": True}
    studentStatus: Literal["enrolled", "new", "leave", "graduated", "unknown"] | None = None
    age: Annotated[int, Field(ge=14, le=100)] | None = None
    citizenship: Literal["KR", "other", "unknown"] | None = None
    incomeBracket: Annotated[int, Field(ge=1, le=10)] | Literal["unknown", "가", "나", "다", "라", "마"] | None = None
    gradeScore: Annotated[int, Field(ge=0, le=100)] | Literal["unknown"] | None = None
    housing: Literal["withParents", "separateRent", "other", "unknown"] | None = None
    ownsHome: bool | Literal["unknown"] | None = None
    participatingRegion: bool | Literal["unknown"] | None = None


class ResultFilters(BaseModel):
    model_config = {"extra": "forbid", "strict": True}
    status: Literal["eligible", "needs_review", "ineligible"] | None = None
    category: str | None = Field(default=None, max_length=100)
    provider: str | None = Field(default=None, max_length=100)
    periodState: Literal["open", "upcoming", "closed"] | None = None


class EducationContext(BaseModel):
    """Optional tab-only academic context; it never decides eligibility."""
    model_config = {"extra": "forbid", "strict": True}
    universityId: Literal["0000070"] | None = None
    universityName: Literal["고려대학교 세종캠퍼스"] | None = None
    majorTrack: Literal["심화전공","이중전공","융합전공","미정"] | None = None
    additionalMajor: str | None = Field(default=None, max_length=60)
    majorId: str | None = Field(default=None, max_length=80)
    majorName: str | None = Field(default=None, max_length=120)
    yearLevel: Annotated[int, Field(ge=1, le=4)] | Literal["unknown"] | None = None
    extraSemester: bool | None = None
    admissionYear: Annotated[int, Field(ge=1950, le=2100)] | Literal["unknown"] | None = None


class TurnContext(BaseModel):
    model_config = {"extra": "forbid", "strict": True}
    intent: Literal["discover", "compare", "overview", "eligibility", "benefit", "application", "documents"]
    ids: list[Annotated[str, Field(max_length=100)]] = Field(max_length=2)


TopicId = Literal["장학금", "전자기기", "교통비", "주거", "생활비", "취업", "교육", "건강", "문화", "기타"]


SearchLabel = Annotated[str, Field(min_length=2, max_length=36, pattern=r"^[가-힣a-zA-Z0-9 ·+.-]+$")]
SearchTerm = Annotated[str, Field(min_length=1, max_length=100)]


AcademicField = Literal["majorId","yearLevel","majorTrack","additionalMajor"]


Detail = Literal["selection","quota","documents","period","method","amount","contact","examples","coverage","factcheck","eligibility","search"]


class SearchState(BaseModel):
    checkedPassages: list[Annotated[str,Field(pattern=r"^[a-f0-9]{20}$")]] = Field(default_factory=list,max_length=24,exclude_if=lambda v:not v)
    researchOwners: list[Annotated[str,Field(pattern=r"^[a-f0-9]{64}$")]] = Field(default_factory=list,max_length=8,exclude_if=lambda v:not v)
    detailNeeds: list[Detail] = Field(default_factory=list,max_length=4,exclude_if=lambda v:not v)
    unresolved: list[Detail] = Field(default_factory=list,max_length=4,exclude_if=lambda v:not v)
    outsideRegion: bool = Field(default=False,exclude_if=lambda v:not v)
    requestedPeriod: Literal["beforeGraduation","thisTerm","nextTerm"] | None = None
    programName: SearchLabel | None = None
    academicField: AcademicField | None = None
    academicSkipped: list[AcademicField] = Field(default_factory=list,max_length=4,exclude_if=lambda x:not x)
    subject: SearchLabel | None = None
    excludedTerms: list[SearchTerm] = Field(default_factory=list, max_length=12, exclude_if=lambda v: not v)
    requiredTerms: list[SearchTerm] = Field(default_factory=list, max_length=6, exclude_if=lambda v: not v)
    availability: Literal["eligible","open","upcoming","all"] | None = None
    destination: str | None = Field(default=None, max_length=12)
    model_config = {"extra": "forbid", "strict": True}
    query: str = Field(default="", max_length=300)
    queryConfirmed: bool = False
    explore: Literal["school", "public"] | None = None
    schoolIds: list[Annotated[str, Field(max_length=100)]] | None = Field(default=None, max_length=12)
    preferences: list[Annotated[str, Field(max_length=20)]] | None = Field(default=None, max_length=12)
    schoolFocus: str | None = Field(default=None, max_length=100)
    officialFocus: str | None = Field(default=None, max_length=140)
    focusedBenefitId: str | None = Field(default=None, max_length=100)
    comparisonIds: list[Annotated[str, Field(max_length=100)]] | None = Field(default=None, max_length=2)
    lastIntent: Literal["discover", "compare", "overview", "eligibility", "benefit", "application", "documents"] | None = None
    recentTurns: list[TurnContext] | None = Field(default=None, max_length=6)
    retryField: Literal["query", "incomeBracket", "gradeScore", "housing", "ownsHome", "participatingRegion"] | None = None
    retryCount: int | None = Field(default=None, ge=1, le=2)
    askedCount: int | None = Field(default=None, ge=0, le=3)
    regionScope: Literal["national", "seoul", "sejong", "both"] = "national"
    sort: Literal["recommended", "deadline", "verified"] = "recommended"
    filters: ResultFilters = Field(default_factory=ResultFilters)


class Topic(SearchState):
    id: SearchLabel


class ChatState(SearchState):
    graduationYearMonth: str | None = Field(default=None,pattern=r"^20[0-9]{2}-(0[1-9]|1[0-2])$")
    nextTermEnrollment: Literal["yes","no"] | None = None
    profile: DraftProfile = Field(default_factory=DraftProfile)
    offer: Literal["watch", "public"] | None = None
    gpa: Annotated[float, Field(ge=0, le=4.5)] | None = None
    gpaScale: Literal["4.3","4.5"] | None = None
    education: EducationContext = Field(default_factory=EducationContext)
    activeTopicId: SearchLabel | None = None
    topics: list[Topic] = Field(default_factory=list, max_length=6, exclude_if=lambda items: not items)

    @model_validator(mode="after")
    def unique_topics(self):
        if len({t.id for t in self.topics}) != len(self.topics):
            raise ValueError("duplicate topic")
        return self


class TurnIntent(BaseModel):
    """One bounded model proposal; never an arbitrary function/URL/SQL."""
    model_config = {"extra": "forbid", "strict": True}
    action: Literal["recommend", "explain", "help", "reset", "out_of_scope", "discover",
                    "overview", "eligibility", "benefit", "application", "documents",
                    "compare", "update_profile", "filter", "clarify"]
    topic: TopicId | None = None
    subject: str | None = Field(default=None, max_length=60)
    exclude: list[SearchTerm] = Field(default_factory=list, max_length=6)
    include: list[SearchTerm] = Field(default_factory=list, max_length=6)
    availability: Literal["eligible","open","upcoming","all"] | None = None
    goals: list[SearchTerm] = Field(default_factory=list, max_length=2)
    searchTerms: list[SearchTerm] = Field(default_factory=list, max_length=6)
    webQueries: list[SearchTerm] = Field(default_factory=list, max_length=2)
    sourceTypes: list[SearchTerm] = Field(default_factory=list, max_length=5)
    requestedInformation: list[SearchTerm] = Field(default_factory=list, max_length=6)
    secondaryTopic: TopicId | None = None
    relation: Literal["continue", "refine", "switch", "resume", "aside", "compound", "clarify"] | None = None
    reply: str | None = Field(default=None, max_length=240)
    profile: DraftProfile = Field(default_factory=DraftProfile)
    quotes: dict[str, str] = Field(default_factory=dict, max_length=8)
    query: str | None = Field(default=None, max_length=300)
    sort: Literal["recommended", "deadline", "verified"] | None = None
    filters: ResultFilters | None = None
    secondBenefitId: str | None = Field(default=None, max_length=100)
    benefitId: str | None = Field(default=None, max_length=100)


class HistoryPair(BaseModel):
    model_config = {"extra":"forbid", "strict":True}
    user: str = Field(max_length=1000)
    assistant: str = Field(max_length=2400)


class ChatRequest(BaseModel):
    resumeTopicId: SearchLabel | None = None
    history: list[HistoryPair] = Field(default_factory=list, max_length=6)
    model_config = {"extra": "forbid", "strict": True}
    action: Literal["onboard", "message", "confirm", "continue", "research_more"] = "message"
    message: str = Field(default="", max_length=1000)
    state: ChatState = Field(default_factory=ChatState)

    @model_validator(mode="after")
    def require_message(self):
        if self.action=="research_more" and (self.message or self.resumeTopicId or not self.state.unresolved
                                             or self.state.outsideRegion or not self.state.queryConfirmed):
            raise ValueError("unresolved research target required")
        if self.action == "message" and not self.message.strip():
            raise ValueError("message is required")
        if self.action == "onboard":
            profile = self.state.profile
            if profile.studentStatus is None or profile.age is None or profile.citizenship is None:
                raise ValueError("onboarding requires studentStatus, age, and citizenship")
        return self
