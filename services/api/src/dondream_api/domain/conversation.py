"""Typed, untrusted conversation inputs. No model output grants authority."""
from typing import Annotated, Literal

from pydantic import BaseModel, Field, model_validator


class DraftProfile(BaseModel):
    model_config = {"extra": "forbid", "strict": True}
    studentStatus: Literal["enrolled", "new", "leave", "graduated", "unknown"] | None = None
    age: Annotated[int, Field(ge=14, le=100)] | None = None
    citizenship: Literal["KR", "other", "unknown"] | None = None
    incomeBracket: Annotated[int, Field(ge=1, le=10)] | Literal["unknown"] | None = None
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


class ChatState(BaseModel):
    model_config = {"extra": "forbid", "strict": True}
    profile: DraftProfile = Field(default_factory=DraftProfile)
    query: str = Field(default="", max_length=300)
    sort: Literal["recommended", "deadline", "verified"] = "recommended"
    filters: ResultFilters = Field(default_factory=ResultFilters)


class TurnIntent(BaseModel):
    """One bounded model proposal; never an arbitrary function/URL/SQL."""
    model_config = {"extra": "forbid", "strict": True}
    action: Literal["recommend", "explain", "help", "reset", "out_of_scope"]
    profile: DraftProfile = Field(default_factory=DraftProfile)
    quotes: dict[str, str] = Field(default_factory=dict, max_length=8)
    query: str | None = Field(default=None, max_length=300)
    sort: Literal["recommended", "deadline", "verified"] | None = None
    filters: ResultFilters | None = None
    benefitId: str | None = Field(default=None, max_length=100)


class ChatRequest(BaseModel):
    model_config = {"extra": "forbid", "strict": True}
    action: Literal["message", "confirm", "continue"] = "message"
    message: str = Field(default="", max_length=1000)
    state: ChatState = Field(default_factory=ChatState)

    @model_validator(mode="after")
    def require_message(self):
        if self.action == "message" and not self.message.strip():
            raise ValueError("message is required")
        return self
