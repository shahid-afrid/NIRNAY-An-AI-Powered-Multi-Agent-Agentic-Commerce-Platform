import uuid

from pydantic import BaseModel, Field, model_validator

from app.agents.schemas import DecisionExplanation
from app.decision.scoring import ScoredComparison
from app.decision.verdict import VerdictResult


class DecideRequest(BaseModel):
    variant_ids: list[uuid.UUID] = Field(min_length=1, max_length=4)
    selected_variant_id: uuid.UUID | None = None

    @model_validator(mode="after")
    def selected_is_compared(self) -> "DecideRequest":
        if self.selected_variant_id is not None and self.selected_variant_id not in self.variant_ids:
            raise ValueError("The laptop you are deciding on must be one of the compared laptops.")
        return self


class DecisionResponse(BaseModel):
    session_id: str
    receipt_id: str
    verdict: VerdictResult
    explanation: DecisionExplanation
    explanation_source: str
    warnings: list[str]
    comparison: ScoredComparison
