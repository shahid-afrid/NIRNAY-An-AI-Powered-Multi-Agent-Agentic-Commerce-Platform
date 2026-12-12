"""Requirement targets derived from what the customer said. Documented in docs/DECISION_ENGINE.md.

Each target records why it exists, so the comparison can show its reasoning.
"""

from dataclasses import dataclass
from decimal import Decimal

from app.agents.schemas import IntentExtraction

HEAVY_USES = {"machine_learning", "gaming", "video_editing", "design"}
WEIGHT_LIMIT_KG = {"high": Decimal("1.5"), "medium": Decimal("1.8")}
BATTERY_MIN_WH = {"high": Decimal("55"), "medium": Decimal("45")}


@dataclass(frozen=True)
class Target:
    key: str
    label: str
    target: str
    reason: str


def uses(req: IntentExtraction) -> set[str]:
    return {u for u in [req.primary_use, *req.secondary_uses] if u}


def derive_targets(req: IntentExtraction) -> list[Target]:
    used = uses(req)
    targets: list[Target] = []

    if req.budget_max_inr:
        targets.append(Target("budget", "Within budget", f"≤ ₹{req.budget_max_inr:,}", "You set this budget."))

    if req.min_ram_gb:
        ram, why = req.min_ram_gb, "You asked for this much memory."
    elif req.ml_workload == "local_training" or "gaming" in used or "video_editing" in used:
        ram, why = 16, "Training models, gaming and video editing need at least 16 GB."
    elif used & {"programming", "machine_learning", "design"}:
        ram, why = 16, "Coding tools, browsers and notebooks run comfortably with 16 GB."
    else:
        ram, why = 8, "8 GB is enough for office work, browsing and study."
    targets.append(Target("ram", "Memory", f"≥ {ram} GB", why))

    storage = 512 if used & (HEAVY_USES | {"programming"}) else 256
    targets.append(Target("storage", "Storage", f"≥ {storage} GB", "Room for tools, projects and datasets." if storage == 512 else "Enough for documents and apps."))

    gpu_needed = req.needs_dedicated_gpu
    if gpu_needed is None and ("gaming" in used or req.ml_workload == "local_training"):
        gpu_needed = True
    if gpu_needed:
        targets.append(Target("dedicated_gpu", "Dedicated graphics", "Required", "Gaming and local model training need a dedicated GPU."))

    if "gaming" in used:
        targets.append(Target("refresh_rate", "Smooth display", "≥ 120 Hz", "Fast motion looks smoother on a high-refresh screen."))

    if req.portability_importance in WEIGHT_LIMIT_KG:
        limit = WEIGHT_LIMIT_KG[req.portability_importance]
        targets.append(Target("weight", "Easy to carry", f"≤ {limit} kg", "You said carrying it matters."))

    if req.battery_importance in BATTERY_MIN_WH:
        minimum = BATTERY_MIN_WH[req.battery_importance]
        targets.append(Target("battery", "Battery capacity", f"≥ {minimum} Wh", "You said battery life matters."))

    if req.operating_system in ("windows", "macos"):
        targets.append(Target("os", "Operating system", req.operating_system, "You prefer this system."))

    return targets


def target_number(target: Target) -> Decimal:
    digits = "".join(ch for ch in target.target if ch.isdigit() or ch == ".")
    return Decimal(digits)
