"""Evidence ledger: what we know about a variant, where it came from, and how far to trust it.

Rules (see docs/DECISION_ENGINE.md, "Evidence rules"):
- Records whose sources disagree on a value make the whole claim CONFLICTING. We never pick one.
- A record older than its freshness window counts as OUTDATED (prices: 30 days, specs: 2 years).
- A claim's status is the weakest status among its current records.
- Key specs with no usable record are reported as missing.
"""

import uuid
from collections import defaultdict
from datetime import UTC, datetime, timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.errors import NotFoundError
from app.db.transaction import transaction
from app.models import ProductEvidence, ProductVariant
from app.schemas.evidence import ClaimSummary, EvidenceCreate, EvidenceLedger, EvidenceRead
from app.schemas.product import KEY_SPECS

FRESHNESS = {"listed_price": timedelta(days=30)}
DEFAULT_FRESHNESS = timedelta(days=730)

# Weakest first: a claim is only as trustworthy as its weakest current record.
STATUS_ORDER = ["conflicting", "outdated", "unverified", "partially_verified", "verified"]
NOT_A_VALUE = "not confirmed"


def effective_status(record: ProductEvidence, now: datetime) -> str:
    if record.status in ("conflicting", "outdated"):
        return record.status
    window = FRESHNESS.get(record.claim, DEFAULT_FRESHNESS)
    if now - record.retrieved_at > window:
        return "outdated"
    return record.status


def summarise_claim(claim: str, records: list[ProductEvidence], now: datetime) -> ClaimSummary:
    values = sorted({r.claim_value for r in records if r.claim_value != NOT_A_VALUE})
    statuses = [effective_status(r, now) for r in records]
    status = min(statuses, key=STATUS_ORDER.index)
    if len(values) > 1:
        status = "conflicting"
    return ClaimSummary(
        claim=claim,
        status=status,
        values=values,
        records=[EvidenceRead.model_validate(r) for r in sorted(records, key=lambda r: r.retrieved_at, reverse=True)],
    )


class EvidenceService:
    def __init__(self, db: Session):
        self.db = db

    def _variant(self, variant_id: uuid.UUID) -> ProductVariant:
        variant = self.db.get(ProductVariant, variant_id)
        if variant is None:
            raise NotFoundError("Laptop configuration not found.")
        return variant

    def ledger(self, variant_id: uuid.UUID, now: datetime | None = None) -> EvidenceLedger:
        now = now or datetime.now(UTC)
        variant = self._variant(variant_id)
        records = self.db.scalars(
            select(ProductEvidence).where(ProductEvidence.variant_id == variant.id)
        ).all()
        by_claim: dict[str, list[ProductEvidence]] = defaultdict(list)
        for record in records:
            by_claim[record.claim].append(record)

        claims = [summarise_claim(c, rs, now) for c, rs in sorted(by_claim.items())]
        known = {c.claim for c in claims if c.values}
        missing = [k for k in KEY_SPECS if getattr(variant, k) is None or k not in known]

        counts = {s: 0 for s in STATUS_ORDER}
        for c in claims:
            counts[c.status] += 1
        return EvidenceLedger(variant_id=variant.id, claims=claims, missing=missing, status_counts=counts)

    def add(self, variant_id: uuid.UUID, data: EvidenceCreate) -> ProductEvidence:
        variant = self._variant(variant_id)
        record = ProductEvidence(
            variant_id=variant.id,
            **data.model_dump(exclude={"source_url"}),
            source_url=str(data.source_url) if data.source_url else None,
        )
        with transaction(self.db):
            self.db.add(record)
        return record
