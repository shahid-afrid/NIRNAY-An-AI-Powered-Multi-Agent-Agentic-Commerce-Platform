"""Deterministic reading of rupee amounts, used to check the budget the model extracted."""

import re

AMOUNT = re.compile(
    r"(?:₹|rs\.?|inr)?\s*(\d+(?:[.,]\d+)*)\s*(k|thousand|lakh|lakhs|lac|l)?\b",
    re.IGNORECASE,
)
MULTIPLIER = {"k": 1_000, "thousand": 1_000, "lakh": 100_000, "lakhs": 100_000, "lac": 100_000, "l": 100_000}


def rupee_amounts(text: str) -> set[int]:
    """All plausible rupee amounts written in the text: 70000, 70,000, 70k, ₹70k, 1.2 lakh."""
    found = set()
    for number, unit in AMOUNT.findall(text):
        if unit:
            value = float(number.replace(",", "")) * MULTIPLIER[unit.lower()]
        else:
            value = float(number.replace(",", ""))
        if value >= 1_000:
            found.add(int(round(value)))
    return found


def budget_is_stated(budget: int, texts: list[str]) -> bool:
    return any(budget in rupee_amounts(t) for t in texts)
