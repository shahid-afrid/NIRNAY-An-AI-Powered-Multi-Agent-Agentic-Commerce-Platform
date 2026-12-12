"""Checks that generated text does not introduce numbers absent from the computed facts."""

import re

NUMBER = re.compile(r"(?<![\w.])(\d{1,3}(?:,\d{2,3})+|\d+(?:\.\d+)?)(?![\w.])")


def _normalise(token: str) -> str:
    value = token.replace(",", "")
    return value.rstrip("0").rstrip(".") if "." in value else value


def numbers_in(text: str) -> set[str]:
    return {_normalise(m) for m in NUMBER.findall(text)}


def ungrounded_numbers(generated: str, facts: str, allowed: set[str] | None = None) -> set[str]:
    """Numbers that appear in `generated` but nowhere in `facts` (or the small allowed set)."""
    allowed = {_normalise(a) for a in (allowed or {"1", "2", "3", "4"})}
    return numbers_in(generated) - numbers_in(facts) - allowed
