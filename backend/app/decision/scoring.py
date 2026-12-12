"""Deterministic decision score. Documented in docs/DECISION_ENGINE.md, "Score".

Every component is a fraction from 0 to 1 multiplied by its weight. A part of a component with
no data scores 0 and is listed under missing evidence: not knowing is never rewarded. The
language model never sees or changes these numbers.
"""

from dataclasses import dataclass, field
from decimal import ROUND_HALF_UP, Decimal

from pydantic import BaseModel

from app.agents.schemas import IntentExtraction
from app.decision.comparison import STRETCH, CandidateComparison, ComparisonResult
from app.decision.rules import HEAVY_USES, derive_targets, target_number, uses
from app.schemas.product import KEY_SPECS, VariantWithProduct, spec_label
from app.services.research_service import has_dedicated_gpu

BASE_WEIGHTS = {
    "requirement_fit": 40,
    "performance": 20,
    "value": 15,
    "evidence": 15,
    "battery_portability": 10,
}
# How much each evidence status is worth. Conflicting and missing evidence are worth nothing.
EVIDENCE_CREDIT = {
    "verified": Decimal(1),
    "partially_verified": Decimal("0.75"),
    "unverified": Decimal("0.25"),
    "outdated": Decimal("0.25"),
    "conflicting": Decimal(0),
}
FIT_CREDIT = {"met": Decimal(1), "partly": Decimal("0.5"), "not_met": Decimal(0), "unknown": Decimal(0)}
LIGHT_KG, HEAVY_KG = Decimal("1.4"), Decimal("2.5")
GOOD_BATTERY_WH = Decimal(60)
LIMITATION_POINTS = {
    "out_of_stock": 10,
    "fixed_memory_heavy_use": 5,
    "conflicting_claim": 3,
}
MAX_CONFLICT_PENALTY = 9
ZERO, ONE = Decimal(0), Decimal(1)


def weights_for(req: IntentExtraction) -> dict[str, int]:
    """Shift weight towards what the customer said matters. Always sums to 100."""
    weights = dict(BASE_WEIGHTS)
    if "high" in (req.portability_importance, req.battery_importance):
        weights["battery_portability"] += 10
        weights["performance"] -= 5
        weights["requirement_fit"] -= 5
    if uses(req) & HEAVY_USES or req.ml_workload == "local_training":
        weights["performance"] += 5
        weights["battery_portability"] -= 5
    if req.budget_flexible is False:
        weights["value"] += 5
        weights["requirement_fit"] -= 5
    return weights


class ScoreComponent(BaseModel):
    key: str
    label: str
    weight: int
    points: Decimal
    reasons: list[str]
    missing: list[str]


class Limitation(BaseModel):
    reason: str
    points: int


class ScoreBreakdown(BaseModel):
    variant_id: str
    sku: str
    total: Decimal
    components: list[ScoreComponent]
    limitations: list[Limitation]
    missing_evidence: list[str]


@dataclass
class _Part:
    reasons: list[str] = field(default_factory=list)
    missing: list[str] = field(default_factory=list)
    fractions: list[Decimal] = field(default_factory=list)

    def add(self, fraction: Decimal | None, reason: str, missing: str) -> None:
        if fraction is None:
            self.fractions.append(ZERO)
            self.missing.append(missing)
        else:
            self.fractions.append(max(ZERO, min(ONE, fraction)))
            self.reasons.append(reason)

    def fraction(self) -> Decimal:
        return sum(self.fractions, ZERO) / len(self.fractions) if self.fractions else ZERO


def _round(value: Decimal) -> Decimal:
    return value.quantize(Decimal("0.1"), rounding=ROUND_HALF_UP)


def _component(key: str, label: str, weight: int, part: _Part) -> ScoreComponent:
    return ScoreComponent(
        key=key, label=label, weight=weight, points=_round(part.fraction() * weight),
        reasons=part.reasons, missing=part.missing,
    )


def requirement_fit(row: CandidateComparison) -> _Part:
    part = _Part()
    for c in row.checks:
        if c.status == "unknown":
            part.add(None, "", f"{c.label}: not confirmed")
        else:
            part.add(FIT_CREDIT[c.status], f"{c.label}: {c.status.replace('_', ' ')} ({c.actual})", "")
    return part


def performance(req: IntentExtraction, v: VariantWithProduct) -> _Part:
    used = uses(req)
    heavy = bool(used & HEAVY_USES) or req.ml_workload == "local_training"
    ram_target = next(target_number(t) for t in derive_targets(req) if t.key == "ram")
    part = _Part()
    part.add(None if v.ram_gb is None else Decimal(v.ram_gb) / ram_target,
             f"{v.ram_gb} GB memory against {ram_target} GB needed", "Memory size")
    cores_wanted = 8 if heavy else 4
    part.add(None if v.cpu_cores is None else Decimal(v.cpu_cores) / cores_wanted,
             f"{v.cpu_cores} processor cores against {cores_wanted} for this use", "Processor core count")
    dedicated = has_dedicated_gpu(v.gpu)
    gpu_needed = req.needs_dedicated_gpu or "gaming" in used or req.ml_workload == "local_training"
    if gpu_needed:
        part.add(None if dedicated is None else (ONE if dedicated else ZERO),
                 f"Graphics: {v.gpu}", "Graphics processor")
    if "gaming" in used:
        part.add(None if v.refresh_rate_hz is None else Decimal(v.refresh_rate_hz) / 120,
                 f"{v.refresh_rate_hz} Hz screen", "Screen refresh rate")
    return part


def value_for_money(req: IntentExtraction, v: VariantWithProduct, fit: Decimal) -> _Part:
    part = _Part()
    if v.listed_price is None:
        part.add(None, "", "Price")
        return part
    if not req.budget_max_inr:
        part.add(None, "", "Budget (needed to judge value)")
        return part
    budget = Decimal(req.budget_max_inr)
    if v.listed_price <= budget:
        factor, note = ONE, "within budget"
    elif v.listed_price <= budget * STRETCH:
        factor, note = Decimal("0.5"), "up to 10% over budget"
    else:
        factor, note = ZERO, "more than 10% over budget"
    part.add(fit * factor, f"₹{v.listed_price:,.0f}, {note}, for the requirement fit above", "Price")
    return part


def evidence_quality(v: VariantWithProduct, claim_statuses: dict[str, str]) -> _Part:
    part = _Part()
    for spec in KEY_SPECS:
        status = claim_statuses.get(spec)
        name = spec_label(spec)
        if getattr(v, spec) is None or status is None:
            part.add(None, "", f"Source for {name.lower()}")
        else:
            part.add(EVIDENCE_CREDIT[status], f"{name}: {status.replace('_', ' ')}", "")
    return part


def battery_portability(v: VariantWithProduct) -> _Part:
    part = _Part()
    part.add(None if v.battery_wh is None else v.battery_wh / GOOD_BATTERY_WH,
             f"{v.battery_wh} Wh battery", "Battery capacity")
    weight = None
    if v.weight_kg is not None:
        weight = (HEAVY_KG - v.weight_kg) / (HEAVY_KG - LIGHT_KG)
    part.add(weight, f"{v.weight_kg} kg", "Weight")
    return part


def limitations(req: IntentExtraction, v: VariantWithProduct, claim_statuses: dict[str, str]) -> list[Limitation]:
    found = []
    if v.availability == "out_of_stock":
        found.append(Limitation(reason="Out of stock", points=LIMITATION_POINTS["out_of_stock"]))
    heavy = bool(uses(req) & HEAVY_USES) or req.ml_workload == "local_training"
    if heavy and v.ram_upgradeable is False:
        found.append(Limitation(reason="Memory cannot be upgraded for heavy work later",
                                points=LIMITATION_POINTS["fixed_memory_heavy_use"]))
    conflicts = sorted(c for c, s in claim_statuses.items() if s == "conflicting")
    if conflicts:
        points = min(len(conflicts) * LIMITATION_POINTS["conflicting_claim"], MAX_CONFLICT_PENALTY)
        names = ", ".join(spec_label(c).lower() for c in conflicts)
        found.append(Limitation(reason=f"Sources disagree on: {names}", points=points))
    return found


def score(
    req: IntentExtraction, v: VariantWithProduct, row: CandidateComparison, claim_statuses: dict[str, str]
) -> ScoreBreakdown:
    weights = weights_for(req)
    fit = requirement_fit(row)
    parts = [
        ("requirement_fit", "Requirement fit", fit),
        ("performance", "Performance for your use", performance(req, v)),
        ("value", "Value for money", value_for_money(req, v, fit.fraction())),
        ("evidence", "Evidence quality", evidence_quality(v, claim_statuses)),
        ("battery_portability", "Battery and portability", battery_portability(v)),
    ]
    components = [_component(key, label, weights[key], part) for key, label, part in parts]
    found = limitations(req, v, claim_statuses)
    total = sum((c.points for c in components), ZERO) - sum(l.points for l in found)
    return ScoreBreakdown(
        variant_id=str(v.id),
        sku=v.sku,
        total=max(ZERO, _round(total)),
        components=components,
        limitations=found,
        missing_evidence=[m for c in components for m in c.missing],
    )


class ScoredComparison(ComparisonResult):
    """A comparison plus each variant's score, highest first."""

    scores: list[ScoreBreakdown]


def score_comparison(
    req: IntentExtraction,
    variants: list[VariantWithProduct],
    comparison: ComparisonResult,
    claim_statuses: dict[str, dict[str, str]],
) -> ScoredComparison:
    rows = {row.variant_id: row for row in comparison.candidates}
    scores = [score(req, v, rows[str(v.id)], claim_statuses.get(str(v.id), {})) for v in variants]
    scores.sort(key=lambda s: s.total, reverse=True)
    return ScoredComparison(**comparison.model_dump(), scores=scores)
