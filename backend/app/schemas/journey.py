import uuid
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator


class JourneyRequest(BaseModel):
    message: str | None = Field(default=None, min_length=3, max_length=2000)
    session_id: uuid.UUID | None = None
    goal: Literal["decide", "buy", "track"] = "decide"
    # The customer's explicit choice to buy a laptop NIRNAY did not give BUY.
    confirm_despite_verdict: bool = False
    variant_ids: list[uuid.UUID] = Field(default_factory=list, max_length=4)
    selected_variant_id: uuid.UUID | None = None

    @model_validator(mode="after")
    def something_to_work_on(self) -> "JourneyRequest":
        if self.goal != "track" and self.message is None and self.session_id is None:
            raise ValueError("Send a message or continue an existing session.")
        if self.selected_variant_id and self.selected_variant_id not in self.variant_ids:
            raise ValueError("The laptop you are deciding on must be one of the chosen laptops.")
        return self


class JourneyStep(BaseModel):
    agent: str
    status: str
    started_at: str
    duration_ms: int
    detail: str


class JourneyResponse(BaseModel):
    run_id: str
    session_id: str | None
    goal: str
    requirements: dict | None
    requirements_complete: bool
    follow_up_questions: list[str]
    research: dict | None
    decision: dict | None
    receipt_id: str | None
    next_actions: list[str]
    cart: dict | None
    checkout: dict | None
    ownership: dict | None
    awaiting: str | None
    error: dict | None
    steps: list[JourneyStep]


class ActivityStep(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    run_id: uuid.UUID
    agent: str
    status: str
    started_at: datetime
    duration_ms: int
    detail: str
    error_code: str | None
