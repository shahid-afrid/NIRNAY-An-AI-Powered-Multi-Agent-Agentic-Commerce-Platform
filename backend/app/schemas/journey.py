import uuid
from typing import Literal

from pydantic import BaseModel, Field, model_validator


class JourneyRequest(BaseModel):
    message: str | None = Field(default=None, min_length=3, max_length=2000)
    session_id: uuid.UUID | None = None
    goal: Literal["decide"] = "decide"

    @model_validator(mode="after")
    def something_to_work_on(self) -> "JourneyRequest":
        if self.message is None and self.session_id is None:
            raise ValueError("Send a message or continue an existing session.")
        return self


class JourneyStep(BaseModel):
    agent: str
    status: str
    started_at: str
    duration_ms: int
    detail: str


class JourneyResponse(BaseModel):
    session_id: str | None
    goal: str
    requirements: dict | None
    requirements_complete: bool
    follow_up_questions: list[str]
    research: dict | None
    awaiting: str | None
    error: dict | None
    steps: list[JourneyStep]
