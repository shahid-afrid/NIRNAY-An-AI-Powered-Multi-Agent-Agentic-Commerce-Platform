"""Builds, stores and reopens Decision Receipts.

A receipt is a snapshot: it is never edited. Reopening one compares the snapshot with the
catalogue today and lists what has changed, so an old verdict is not mistaken for a current one.
"""

import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.agents.decision_agent import DecisionAgentResult
from app.agents.schemas import IntentExtraction
from app.core.errors import NotFoundError
from app.db.transaction import transaction
from app.decision.scoring import ScoredComparison
from app.models import DecisionReceipt, ProductVariant, User
from app.schemas.evidence import EvidenceLedger
from app.schemas.product import VariantWithProduct, spec_label
from app.schemas.receipt import (
    PriceAssessment,
    ReceiptAlternative,
    ReceiptContent,
    ReceiptProduct,
    ReceiptRead,
    ReceiptSource,
    ReceiptSummary,
    SpecLine,
)

# Shown in this order. Stored as a list because PostgreSQL JSONB does not keep key order.
SPEC_UNITS = {
    "processor": "", "cpu_cores": "", "ram_gb": " GB", "ram_type": "", "ram_upgradeable": "",
    "storage_gb": " GB", "storage_type": "", "gpu": "", "gpu_vram_gb": " GB", "display_size_in": " in",
    "display_resolution": "", "refresh_rate_hz": " Hz", "panel_type": "", "battery_wh": " Wh",
    "weight_kg": " kg", "operating_system": "",
}


def _text(value, unit: str = "") -> str | None:
    if value is None:
        return None
    if isinstance(value, bool):
        return "Yes" if value else "No"
    return f"{value}{unit}"


def _rupees(amount) -> str:
    return "unknown" if amount is None else f"₹{amount:,.0f}"


def build_content(
    requirements: IntentExtraction,
    variants: list[VariantWithProduct],
    scored: ScoredComparison,
    ledgers: dict[str, EvidenceLedger],
    outcome: DecisionAgentResult,
) -> ReceiptContent:
    verdict = outcome.verdict
    chosen_id = verdict.selected_variant_id
    v = next(x for x in variants if str(x.id) == chosen_id)
    row = next(c for c in scored.candidates if c.variant_id == chosen_id)
    score = next(s for s in scored.scores if s.variant_id == chosen_id)
    ledger = ledgers[chosen_id]
    claims = {c.claim: c for c in ledger.claims}
    value = next(c for c in score.components if c.key == "value")

    price_claim = claims.get("listed_price")
    price_evidence = price_claim.status if price_claim else "no source"
    if v.listed_price is None:
        note = "No checked price, so value for money could not be judged."
    else:
        note = f"Value scored {value.points} of {value.weight}. " + (" ".join(value.reasons) or "")

    risks = [item.reason for item in score.limitations]
    risks += [r.detail for r in verdict.reasons if r.rule in ("price_not_current", "requirement_unconfirmed", "out_of_stock")]

    return ReceiptContent(
        requirements=requirements,
        product=ReceiptProduct(variant_id=chosen_id, sku=v.sku, name=row.name, merchant=v.merchant),
        specifications=[
            SpecLine(key=f, label=spec_label(f), value=_text(getattr(v, f), unit)) for f, unit in SPEC_UNITS.items()
        ],
        requirement_checks=row.checks,
        advantages=row.advantages,
        disadvantages=row.disadvantages,
        risks=list(dict.fromkeys(risks)),
        price=PriceAssessment(
            listed_price=v.listed_price, price_evidence=price_evidence.replace("_", " "),
            value_points=value.points, value_weight=value.weight, note=note.strip(),
        ),
        score_components=score.components,
        limitations=score.limitations,
        alternatives=[
            ReceiptAlternative(
                variant_id=s.variant_id, sku=s.sku, score=s.total,
                name=next(c.name for c in scored.candidates if c.variant_id == s.variant_id),
            )
            for s in scored.scores if s.variant_id != chosen_id
        ],
        evidence_sources=[
            ReceiptSource(
                claim=r.claim, label=spec_label(r.claim), value=r.claim_value, source_name=r.source_name, source_url=r.source_url,
                retrieved_at=r.retrieved_at, status=c.status,
            )
            for c in ledger.claims for r in c.records
        ],
        missing_information=list(dict.fromkeys(verdict.missing_evidence)),
        verdict=verdict,
        explanation=outcome.explanation,
        explanation_source=outcome.explanation_source,
    )


class ReceiptService:
    def __init__(self, db: Session):
        self.db = db

    def save(self, user: User, session_id: uuid.UUID, content: ReceiptContent) -> DecisionReceipt:
        receipt = DecisionReceipt(
            user_id=user.id,
            session_id=session_id,
            variant_id=uuid.UUID(content.product.variant_id),
            verdict=content.verdict.verdict,
            content=content.model_dump(mode="json"),
        )
        with transaction(self.db):
            self.db.add(receipt)
        return receipt

    def list_for(self, user: User) -> list[ReceiptSummary]:
        receipts = self.db.scalars(
            select(DecisionReceipt)
            .where(DecisionReceipt.user_id == user.id)
            .order_by(DecisionReceipt.created_at.desc())
        ).all()
        return [
            ReceiptSummary(
                id=r.id, verdict=r.verdict, created_at=r.created_at,
                product_name=r.content["product"]["name"], score=r.content["verdict"]["score"],
            )
            for r in receipts
        ]

    def get_for(self, user: User, receipt_id: uuid.UUID) -> ReceiptRead:
        receipt = self.db.get(DecisionReceipt, receipt_id)
        if receipt is None or receipt.user_id != user.id:
            raise NotFoundError("Decision receipt not found.")
        content = ReceiptContent.model_validate(receipt.content)
        return ReceiptRead(
            id=receipt.id, session_id=receipt.session_id, created_at=receipt.created_at,
            content=content, changes_since=self.changes_since(receipt, content),
        )

    def changes_since(self, receipt: DecisionReceipt, content: ReceiptContent) -> list[str]:
        variant = self.db.get(ProductVariant, receipt.variant_id) if receipt.variant_id else None
        if variant is None:
            return ["This laptop configuration is no longer in the catalogue."]
        changes = []
        then, now = content.price.listed_price, variant.listed_price
        if then != now:
            changes.append(f"Price changed from {_rupees(then)} to {_rupees(now)}.")
        if variant.availability == "out_of_stock":
            changes.append("Now out of stock.")
        return changes
