"""Deterministic verdict: BUY, WAIT, ALTERNATIVE or AVOID. Documented in docs/DECISION_ENGINE.md.

The verdict is computed from the comparison, the score and the evidence. A language model may
explain it afterwards but can never choose or change it.
"""

from decimal import Decimal
from typing import Literal

from pydantic import BaseModel

from app.decision.scoring import ScoreBreakdown, ScoredComparison
from app.schemas.product import VariantWithProduct

Verdict = Literal["BUY", "WAIT", "ALTERNATIVE", "AVOID"]
Confidence = Literal["high", "medium", "low"]

MIN_SCORE_TO_BUY = Decimal(60)
AVOID_BELOW = Decimal(35)
ALTERNATIVE_MARGIN = Decimal(8)
HARD_REQUIREMENTS = {"dedicated_gpu", "os"}
TRUSTED_PRICE = {"verified", "partially_verified"}


class VerdictReason(BaseModel):
    rule: str
    detail: str


class VerdictResult(BaseModel):
    verdict: Verdict
    selected_variant_id: str
    selected_sku: str
    alternative_variant_id: str | None = None
    alternative_sku: str | None = None
    score: Decimal
    confidence: Confidence
    reasons: list[VerdictReason]
    missing_evidence: list[str]


def avoid_reasons(scored: ScoredComparison, s: ScoreBreakdown) -> list[VerdictReason]:
    row = next(c for c in scored.candidates if c.variant_id == s.variant_id)
    reasons = [
        VerdictReason(rule="hard_requirement_missed", detail=f"{c.label}: {c.actual}, you need {c.target}")
        for c in row.checks
        if c.key in HARD_REQUIREMENTS and c.status == "not_met"
    ]
    reasons += [
        VerdictReason(rule="over_budget", detail=f"{c.actual} is more than 10% over your budget")
        for c in row.checks
        if c.key == "budget" and c.status == "not_met"
    ]
    if s.total < AVOID_BELOW:
        reasons.append(VerdictReason(rule="low_score", detail=f"Scores {s.total} of 100 for your needs"))
    return reasons


def wait_reasons(
    scored: ScoredComparison, s: ScoreBreakdown, variant: VariantWithProduct, statuses: dict[str, str]
) -> list[VerdictReason]:
    row = next(c for c in scored.candidates if c.variant_id == s.variant_id)
    reasons = []
    if variant.listed_price is None:
        reasons.append(VerdictReason(rule="price_unknown", detail="No checked price for this configuration"))
    elif statuses.get("listed_price") not in TRUSTED_PRICE:
        status = statuses.get("listed_price", "no source").replace("_", " ")
        reasons.append(VerdictReason(rule="price_not_current", detail=f"The price on record is {status}; check today's price"))
    if variant.availability == "out_of_stock":
        reasons.append(VerdictReason(rule="out_of_stock", detail="Out of stock"))
    unknown = [c.label for c in row.checks if c.status == "unknown"]
    if unknown:
        reasons.append(VerdictReason(rule="requirement_unconfirmed", detail="Not confirmed: " + ", ".join(unknown)))
    if s.total < MIN_SCORE_TO_BUY:
        reasons.append(VerdictReason(rule="score_below_buy", detail=f"Scores {s.total} of 100; buying needs {MIN_SCORE_TO_BUY}"))
    return reasons


def confidence(s: ScoreBreakdown) -> Confidence:
    evidence = next(c for c in s.components if c.key == "evidence")
    share = evidence.points / evidence.weight if evidence.weight else Decimal(0)
    if share >= Decimal("0.75") and not s.missing_evidence:
        return "high"
    return "medium" if share >= Decimal("0.4") else "low"


def decide(
    variants: list[VariantWithProduct],
    scored: ScoredComparison,
    claim_statuses: dict[str, dict[str, str]],
    selected_variant_id: str | None = None,
) -> VerdictResult:
    by_id = {str(v.id): v for v in variants}
    ranked = scored.scores
    selected = next((s for s in ranked if s.variant_id == selected_variant_id), ranked[0])

    def result(verdict: Verdict, reasons: list[VerdictReason], alternative: ScoreBreakdown | None = None):
        return VerdictResult(
            verdict=verdict,
            selected_variant_id=selected.variant_id,
            selected_sku=selected.sku,
            alternative_variant_id=alternative.variant_id if alternative else None,
            alternative_sku=alternative.sku if alternative else None,
            score=selected.total,
            confidence=confidence(selected),
            reasons=reasons,
            missing_evidence=selected.missing_evidence,
        )

    better = [
        s for s in ranked
        if s.variant_id != selected.variant_id and not avoid_reasons(scored, s) and s.total > selected.total
    ]
    problems = avoid_reasons(scored, selected)
    if problems:
        if better:
            alt = better[0]
            return result("ALTERNATIVE", [*problems, VerdictReason(
                rule="better_option", detail=f"{alt.sku} avoids these problems and scores {alt.total}")], alt)
        return result("AVOID", problems)

    if better and better[0].total - selected.total >= ALTERNATIVE_MARGIN:
        alt = better[0]
        return result("ALTERNATIVE", [VerdictReason(
            rule="better_option", detail=f"{alt.sku} scores {alt.total} against {selected.total}")], alt)

    waits = wait_reasons(scored, selected, by_id[selected.variant_id], claim_statuses.get(selected.variant_id, {}))
    if waits:
        return result("WAIT", waits)
    return result("BUY", [VerdictReason(
        rule="meets_needs", detail=f"Meets your stated needs and scores {selected.total} of 100")])
