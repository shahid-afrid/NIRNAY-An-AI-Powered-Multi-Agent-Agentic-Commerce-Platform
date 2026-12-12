from decimal import Decimal
from typing import Literal

from pydantic import BaseModel

from app.schemas.evidence import ClaimSummary
from app.schemas.product import VariantWithProduct

PriceFit = Literal["within_budget", "over_budget_stretch", "price_unknown", "no_budget"]


class Candidate(BaseModel):
    variant: VariantWithProduct
    price_fit: PriceFit
    claims: list[ClaimSummary]
    missing: list[str]
    conflicts: list[str]
    outdated: list[str]


class ResearchResult(BaseModel):
    candidates: list[Candidate]
    excluded: dict[str, int]
    catalogue_size: int
    notes: list[str]
    budget_stretch_inr: Decimal | None = None
