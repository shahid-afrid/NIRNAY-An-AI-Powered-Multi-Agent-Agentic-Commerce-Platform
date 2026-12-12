"""Structured formats the language model must return, one per agent task.

These are deliberately strict: unknown fields are rejected and values are bounded, so an answer
that drifts from the format fails validation instead of leaking into the application.
"""

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

CustomerType = Literal[
    "student", "cs_student", "data_science_student", "developer", "professional", "gamer", "general"
]
Usage = Literal[
    "programming", "machine_learning", "gaming", "office", "browsing", "video_editing", "design", "college_work"
]
Level = Literal["low", "medium", "high"]


class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid")


class IntentExtraction(Strict):
    customer_type: CustomerType | None = None
    budget_max_inr: int | None = Field(default=None, ge=10_000, le=1_000_000)
    budget_flexible: bool | None = None
    primary_use: Usage | None = None
    secondary_uses: list[Usage] = Field(default_factory=list, max_length=5)
    ml_workload: Literal["none", "learning_basics", "local_training"] | None = None
    min_ram_gb: int | None = Field(default=None, ge=4, le=128)
    needs_dedicated_gpu: bool | None = None
    portability_importance: Level | None = None
    battery_importance: Level | None = None
    preferred_brands: list[str] = Field(default_factory=list, max_length=5)
    avoided_brands: list[str] = Field(default_factory=list, max_length=5)
    operating_system: Literal["windows", "macos", "linux", "any"] | None = None
    follow_up_questions: list[str] = Field(default_factory=list, max_length=3)


class ResearchSummary(Strict):
    summary: str = Field(max_length=1200)
    gaps: list[str] = Field(default_factory=list, max_length=10)


class DecisionExplanation(Strict):
    headline: str = Field(max_length=160)
    why: str = Field(max_length=1500)
    compromises: list[str] = Field(default_factory=list, max_length=6)
    missing_information: list[str] = Field(default_factory=list, max_length=8)
