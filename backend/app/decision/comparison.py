"""Deterministic comparison of exact variants against requirement targets and each other.

No language model is involved. Unknown data gives "unknown", never "met".
"""

from decimal import Decimal
from typing import Literal

from pydantic import BaseModel

from app.agents.schemas import IntentExtraction
from app.decision.rules import Target, derive_targets, target_number
from app.schemas.product import VariantWithProduct
from app.services.research_service import has_dedicated_gpu

CheckStatus = Literal["met", "partly", "not_met", "unknown"]
STRETCH = Decimal("1.10")


class RequirementCheck(BaseModel):
    key: str
    label: str
    target: str
    status: CheckStatus
    actual: str


class CandidateComparison(BaseModel):
    variant_id: str
    sku: str
    name: str
    checks: list[RequirementCheck]
    met: int
    not_met: int
    unknown: int
    advantages: list[str]
    disadvantages: list[str]


class ComparisonResult(BaseModel):
    targets: list[dict]
    candidates: list[CandidateComparison]


def _fmt(value, unit="") -> str:
    return "unknown" if value is None else f"{value}{unit}"


def check(target: Target, v: VariantWithProduct) -> RequirementCheck:
    def result(status: CheckStatus, actual: str) -> RequirementCheck:
        return RequirementCheck(key=target.key, label=target.label, target=target.target, status=status, actual=actual)

    if target.key == "budget":
        if v.listed_price is None:
            return result("unknown", "price not checked")
        budget = target_number(target)
        actual = f"₹{v.listed_price:,.0f}"
        if v.listed_price <= budget:
            return result("met", actual)
        return result("partly" if v.listed_price <= budget * STRETCH else "not_met", actual)
    if target.key in ("ram", "storage", "refresh_rate", "battery"):
        field, unit = {
            "ram": ("ram_gb", " GB"), "storage": ("storage_gb", " GB"),
            "refresh_rate": ("refresh_rate_hz", " Hz"), "battery": ("battery_wh", " Wh"),
        }[target.key]
        value = getattr(v, field)
        if value is None:
            return result("unknown", "unknown")
        return result("met" if Decimal(value) >= target_number(target) else "not_met", _fmt(value, unit))
    if target.key == "weight":
        if v.weight_kg is None:
            return result("unknown", "unknown")
        return result("met" if v.weight_kg <= target_number(target) else "not_met", f"{v.weight_kg} kg")
    if target.key == "dedicated_gpu":
        dedicated = has_dedicated_gpu(v.gpu)
        if dedicated is None:
            return result("unknown", "unknown")
        return result("met" if dedicated else "not_met", v.gpu)
    if target.key == "os":
        os_name = v.operating_system
        if os_name is None:
            is_mac = v.brand.lower() == "apple"
            return result("met" if (target.target == "macos") == is_mac else "not_met", "macOS" if is_mac else "not macOS")
        matches = target.target in os_name.lower().replace(" ", "")
        return result("met" if matches else "not_met", os_name)
    return result("unknown", "unknown")


# (field, label, higher_is_better, unit)
RELATIVE = [
    ("listed_price", "price", False, "₹"),
    ("ram_gb", "memory", True, " GB"),
    ("storage_gb", "storage", True, " GB"),
    ("battery_wh", "battery capacity", True, " Wh"),
    ("weight_kg", "weight", False, " kg"),
    ("refresh_rate_hz", "screen refresh rate", True, " Hz"),
]


def relative_points(variants: list[VariantWithProduct]) -> dict[str, tuple[list[str], list[str]]]:
    points = {str(v.id): ([], []) for v in variants}
    if len(variants) < 2:
        return points
    for field, label, higher, unit in RELATIVE:
        known = [(v, getattr(v, field)) for v in variants if getattr(v, field) is not None]
        if len(known) < 2:
            continue
        values = [val for _, val in known]
        best, worst = (max(values), min(values)) if higher else (min(values), max(values))
        if best == worst:
            continue
        for v, val in known:
            shown = f"₹{val:,.0f}" if unit == "₹" else f"{val}{unit}"
            if val == best:
                points[str(v.id)][0].append(f"Best {label} in this comparison ({shown})")
            elif val == worst:
                points[str(v.id)][1].append(f"Weakest {label} in this comparison ({shown})")
    for v in variants:
        if has_dedicated_gpu(v.gpu) and not all(has_dedicated_gpu(o.gpu) for o in variants):
            points[str(v.id)][0].append(f"Dedicated graphics ({v.gpu})")
        if v.ram_upgradeable is False:
            points[str(v.id)][1].append("Memory cannot be upgraded later")
    return points


def compare(req: IntentExtraction, variants: list[VariantWithProduct]) -> ComparisonResult:
    targets = derive_targets(req)
    relative = relative_points(variants)
    rows = []
    for v in variants:
        checks = [check(t, v) for t in targets]
        advantages, disadvantages = relative[str(v.id)]
        for c in checks:
            if c.status == "not_met":
                disadvantages.append(f"Misses your {c.label.lower()} need: {c.actual} vs {c.target}")
            elif c.status == "unknown":
                disadvantages.append(f"Unknown {c.label.lower()}: not confirmed by any source")
        rows.append(
            CandidateComparison(
                variant_id=str(v.id),
                sku=v.sku,
                name=f"{v.brand} {v.family} {v.model} ({v.variant_name})",
                checks=checks,
                met=sum(c.status == "met" for c in checks),
                not_met=sum(c.status == "not_met" for c in checks),
                unknown=sum(c.status == "unknown" for c in checks),
                advantages=advantages,
                disadvantages=disadvantages,
            )
        )
    return ComparisonResult(
        targets=[{"key": t.key, "label": t.label, "target": t.target, "reason": t.reason} for t in targets],
        candidates=rows,
    )
