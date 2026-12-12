"""Catalogue research: find exact variants that could fit the requirements, with their evidence.

Hard requirements exclude a variant; everything else is left to the comparison and scoring
engines. A variant is never excluded because data is missing; missing data is reported instead.
"""

from datetime import UTC, datetime
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.agents.schemas import IntentExtraction
from app.models import ProductVariant
from app.repositories.product_repository import INTEGRATED_GPU_MARKERS
from app.schemas.research import Candidate, ResearchResult
from app.services.catalogue_service import to_variant_with_product
from app.services.evidence_service import EvidenceService

# Up to 10% over budget is kept as a possible "stretch" so the decision can say so honestly.
STRETCH = Decimal("0.10")
MAX_CANDIDATES = 12


def has_dedicated_gpu(gpu: str | None) -> bool | None:
    if gpu is None:
        return None
    return not any(marker in gpu.lower() for marker in INTEGRATED_GPU_MARKERS)


def exclusion_reason(v: ProductVariant, req: IntentExtraction, ceiling: Decimal | None) -> str | None:
    brand = v.product.brand.lower()
    if req.avoided_brands and brand in {b.lower() for b in req.avoided_brands}:
        return "avoided_brand"
    if req.preferred_brands and brand not in {b.lower() for b in req.preferred_brands}:
        return "not_preferred_brand"
    if req.operating_system == "macos" and brand != "apple":
        return "operating_system"
    if req.operating_system in ("windows", "linux") and brand == "apple":
        return "operating_system"
    if ceiling is not None and v.listed_price is not None and v.listed_price > ceiling:
        return "over_budget"
    if req.min_ram_gb is not None and v.ram_gb is not None and v.ram_gb < req.min_ram_gb:
        return "too_little_ram"
    if req.needs_dedicated_gpu and has_dedicated_gpu(v.gpu) is False:
        return "no_dedicated_gpu"
    if v.availability == "out_of_stock":
        return "out_of_stock"
    return None


class ResearchService:
    def __init__(self, db: Session):
        self.db = db
        self.evidence = EvidenceService(db)

    def research(self, req: IntentExtraction, now: datetime | None = None) -> ResearchResult:
        now = now or datetime.now(UTC)
        budget = Decimal(req.budget_max_inr) if req.budget_max_inr else None
        ceiling = budget * (1 + STRETCH) if budget else None
        variants = self.db.scalars(select(ProductVariant).options(joinedload(ProductVariant.product))).all()

        excluded: dict[str, int] = {}
        candidates: list[Candidate] = []
        for v in variants:
            reason = exclusion_reason(v, req, ceiling)
            if reason:
                excluded[reason] = excluded.get(reason, 0) + 1
                continue
            if budget is None:
                fit = "no_budget"
            elif v.listed_price is None:
                fit = "price_unknown"
            elif v.listed_price <= budget:
                fit = "within_budget"
            else:
                fit = "over_budget_stretch"
            ledger = self.evidence.ledger(v.id, now=now)
            candidates.append(
                Candidate(
                    variant=to_variant_with_product(v),
                    price_fit=fit,
                    claims=ledger.claims,
                    missing=ledger.missing,
                    conflicts=[c.claim for c in ledger.claims if c.status == "conflicting"],
                    outdated=[c.claim for c in ledger.claims if c.status == "outdated"],
                )
            )

        order = {"within_budget": 0, "no_budget": 1, "over_budget_stretch": 2, "price_unknown": 3}
        candidates.sort(key=lambda c: (order[c.price_fit], len(c.missing), c.variant.listed_price or Decimal("1e12")))
        notes = []
        if not variants:
            notes.append("The catalogue is empty.")
        elif not candidates:
            notes.append("No laptop in the catalogue meets the hard requirements.")
        if any(c.price_fit == "price_unknown" for c in candidates):
            notes.append("Some laptops have no checked price; they cannot be confirmed as within budget.")
        if any(c.outdated for c in candidates):
            notes.append("Some prices or specifications are outdated and need re-checking before buying.")
        return ResearchResult(
            candidates=candidates[:MAX_CANDIDATES],
            excluded=excluded,
            catalogue_size=len(variants),
            notes=notes,
            budget_stretch_inr=ceiling,
        )
