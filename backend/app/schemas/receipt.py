"""Decision Receipt: a frozen record of what NIRNAY recommended and why, kept for revisiting."""

import uuid
from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict

from app.agents.schemas import DecisionExplanation, IntentExtraction
from app.decision.comparison import RequirementCheck
from app.decision.scoring import Limitation, ScoreComponent
from app.decision.verdict import VerdictResult

RULES_VERSION = "decision-rules-1"


class ReceiptProduct(BaseModel):
    variant_id: str
    sku: str
    name: str
    merchant: str | None


class SpecLine(BaseModel):
    key: str
    label: str
    value: str | None


class PriceAssessment(BaseModel):
    listed_price: Decimal | None
    price_evidence: str
    value_points: Decimal
    value_weight: int
    note: str


class ReceiptAlternative(BaseModel):
    variant_id: str
    sku: str
    name: str
    score: Decimal


class ReceiptSource(BaseModel):
    claim: str
    label: str
    value: str
    source_name: str
    source_url: str | None
    retrieved_at: datetime
    status: str


class ReceiptContent(BaseModel):
    rules_version: str = RULES_VERSION
    requirements: IntentExtraction
    product: ReceiptProduct
    specifications: list[SpecLine]
    requirement_checks: list[RequirementCheck]
    advantages: list[str]
    disadvantages: list[str]
    risks: list[str]
    price: PriceAssessment
    score_components: list[ScoreComponent]
    limitations: list[Limitation]
    alternatives: list[ReceiptAlternative]
    evidence_sources: list[ReceiptSource]
    missing_information: list[str]
    verdict: VerdictResult
    explanation: DecisionExplanation
    explanation_source: str


class ReceiptSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    verdict: str
    created_at: datetime
    product_name: str
    score: Decimal


class ReceiptRead(BaseModel):
    id: uuid.UUID
    session_id: uuid.UUID | None
    created_at: datetime
    content: ReceiptContent
    changes_since: list[str]
