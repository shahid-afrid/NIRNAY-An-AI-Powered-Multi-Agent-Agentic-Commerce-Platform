import uuid

from pydantic import BaseModel, Field

from app.agents.schemas import IntentExtraction


class AssistantMessage(BaseModel):
    message: str = Field(min_length=3, max_length=2000)
    session_id: uuid.UUID | None = None


class RequirementsResponse(BaseModel):
    session_id: uuid.UUID
    requirements: IntentExtraction
    follow_up_questions: list[str]
    missing_essentials: list[str]
    is_complete: bool
    discarded: list[str] = Field(default_factory=list)
    source: str


class RequirementsUpdate(BaseModel):
    """A customer's own correction. Replaces the whole requirement set for the session."""

    requirements: IntentExtraction
