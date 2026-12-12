import uuid
from datetime import date, datetime
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, Field

CoverageKind = Literal["warranty", "returns"]
# active and ended need a verified source; unconfirmed rests on unverified or outdated sources only.
CoverageStatus = Literal["active", "ended", "unconfirmed", "conflicting", "unknown"]


class CoverageSource(BaseModel):
    name: str
    url: str | None
    retrieved_at: datetime
    status: str
    value: str


class Coverage(BaseModel):
    kind: CoverageKind
    label: str
    status: CoverageStatus
    length: str | None = None
    ends_on: date | None = None
    days_left: int | None = None
    sources: list[CoverageSource] = []
    note: str


class TimelineEvent(BaseModel):
    at: datetime
    title: str
    detail: str | None = None


class OwnedItem(BaseModel):
    variant_id: uuid.UUID
    name: str
    quantity: int
    unit_price: Decimal
    coverage: list[Coverage]


class OwnershipRead(BaseModel):
    order_id: uuid.UUID
    status: str
    is_sandbox: bool
    placed_at: datetime
    total_amount: Decimal
    currency: str
    items: list[OwnedItem]
    timeline: list[TimelineEvent]
    sandbox_note: str | None


class OwnershipQuestion(BaseModel):
    question: str = Field(min_length=3, max_length=300)


class GeneratedAnswer(BaseModel):
    """What Gemini returns. It is checked against the facts before anyone sees it."""

    answer: str = Field(max_length=900)
    answered_from_facts: bool


class OwnershipAnswer(BaseModel):
    question: str
    answer: str
    answer_source: Literal["gemini", "template"]
    warnings: list[str] = []


class OwnedLaptop(BaseModel):
    order_id: uuid.UUID
    variant_id: uuid.UUID
    name: str
    quantity: int
    unit_price: Decimal
    placed_at: datetime
    is_sandbox: bool
    coverage: list[Coverage]


class Deadline(BaseModel):
    order_id: uuid.UUID
    name: str
    kind: CoverageKind
    label: str
    status: CoverageStatus
    ends_on: date
    days_left: int
    soon: bool


class OpenQuestion(BaseModel):
    order_id: uuid.UUID
    name: str
    kind: CoverageKind
    label: str
    status: CoverageStatus
    note: str


class OwnershipOverview(BaseModel):
    laptops: list[OwnedLaptop]
    coming_up: list[Deadline]
    open_questions: list[OpenQuestion]
    total_paid: Decimal
    any_sandbox: bool
