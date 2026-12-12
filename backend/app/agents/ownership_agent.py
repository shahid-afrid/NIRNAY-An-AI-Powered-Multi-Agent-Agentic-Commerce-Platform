"""Ownership Agent: what the customer owns, what covers it and until when, from stored records only.

Warranty and return periods come from evidence records (claims `warranty_months` and
`return_window_days`) with their sources. Nothing is assumed: with no source the period is unknown,
and when sources disagree both values are shown and no date is worked out. Gemini may word the answer
to a question, but every number in that answer must already be in the order record.
"""

import calendar
import logging
import re
from datetime import date, timedelta
from decimal import Decimal

from app.agents.grounding import ungrounded_numbers
from app.agents.prompts.ownership import OWNERSHIP_ANSWER
from app.llm.client import GeminiClient
from app.llm.errors import LLMError
from app.models import ProductEvidence
from app.schemas.ownership import Coverage, CoverageSource, GeneratedAnswer, OwnershipAnswer, OwnershipRead

logger = logging.getLogger(__name__)

PERIODS = {  # kind: (evidence claim, unit, label)
    "warranty": ("warranty_months", "months", "Warranty"),
    "returns": ("return_window_days", "days", "Return window"),
}
COVERAGE_CLAIMS = {claim for claim, _, _ in PERIODS.values()}
TRUSTED = {"verified", "partially_verified"}
SANDBOX_NOTE = (
    "This is a sandbox order: nothing was bought from a shop and no money moved, so no warranty or return "
    "window is really running. The dates show how NIRNAY would track a real purchase."
)
SANDBOX_REMINDER = "Sandbox order: no shop received it and no money moved."
WHOLE_NUMBER = re.compile(r"^\s*(\d{1,3})\s*$")
# Words a sandbox answer must not use about this order: nothing ships and nothing is refunded.
REAL_WORLD_CLAIM = re.compile(r"\b(shipped|delivered|dispatched|out for delivery|refunded|will be refunded)\b", re.I)


def add_months(day: date, months: int) -> date:
    index = day.month - 1 + months
    year, month = day.year + index // 12, index % 12 + 1
    return date(year, month, min(day.day, calendar.monthrange(year, month)[1]))


def when(day: date) -> str:
    return f"{day.day} {day:%b %Y}"


def _rupees(amount: Decimal) -> str:
    return f"₹{amount:,.0f}"


def _period(amount: int, unit: str) -> str:
    return f"{amount} {unit if amount != 1 else unit[:-1]}"


def _amount(value: str) -> int | None:
    match = WHOLE_NUMBER.match(value)
    return int(match.group(1)) if match else None


def coverage(kind: str, evidence: list[ProductEvidence], start: date, today: date) -> Coverage:
    """One period (warranty or returns) for one laptop, counted from the order date."""
    claim, unit, label = PERIODS[kind]
    records = sorted((e for e in evidence if e.claim == claim), key=lambda e: e.retrieved_at, reverse=True)
    sources = [
        CoverageSource(name=e.source_name, url=e.source_url, retrieved_at=e.retrieved_at, status=e.status,
                       value=e.claim_value)
        for e in records
    ]
    if not records:
        return Coverage(kind=kind, label=label, status="unknown",
                        note=f"No source we hold states the {label.lower()} for this laptop. "
                             "Check the invoice or the brand's support site.")

    amounts = {_amount(e.claim_value) for e in records}
    if None in amounts:
        return Coverage(kind=kind, label=label, status="unknown", sources=sources,
                        note=f"A source gives the {label.lower()} in a form NIRNAY cannot count from. "
                             "Check the invoice.")
    if len(amounts) > 1 or any(e.status == "conflicting" for e in records):
        listed = "; ".join(f"{_period(_amount(e.claim_value), unit)} ({e.source_name})" for e in records)
        return Coverage(kind=kind, label=label, status="conflicting", sources=sources,
                        note=f"Sources disagree on the {label.lower()}: {listed}. Check the invoice.")

    amount = amounts.pop()
    ends = add_months(start, amount) if unit == "months" else start + timedelta(days=amount)
    days_left = (ends - today).days
    length = _period(amount, unit)
    names = ", ".join(sorted({e.source_name for e in records}))
    running = f"ended on {when(ends)}" if days_left < 0 else f"runs until {when(ends)}"
    if not any(e.status in TRUSTED for e in records):
        status, note = "unconfirmed", (f"{length} according to {names}, which is not verified. If that is right, "
                                       f"it {running}. Confirm it on the invoice.")
    elif days_left < 0:
        status, note = "ended", f"{label} of {length} ({names}) {running}."
    else:
        status, note = "active", f"{label} of {length} ({names}), counted from the order date, {running}."
    return Coverage(kind=kind, label=label, status=status, length=length, ends_on=ends, days_left=days_left,
                    sources=sources, note=note)


def _status_sentence(record: OwnershipRead) -> str:
    placed = when(record.placed_at.date())
    if record.status != "confirmed":
        return f"The payment for this order on {placed} did not go through, so nothing was ordered."
    if record.is_sandbox:
        return f"The sandbox order was confirmed on {placed}. Nothing will be shipped, because no shop received it."
    return f"The order was confirmed on {placed}."


TOPICS = (
    ("warranty", ("warranty", "guarantee", "repair")),
    ("returns", ("return", "refund", "exchange", "replace")),
)


def template_answer(record: OwnershipRead, question: str) -> str:
    """A plain answer built only from the record, used without Gemini or when its answer is rejected."""
    asked = question.lower()
    parts: list[str] = []
    if any(word in asked for word in ("status", "deliver", "ship", "arrive", "track", "where")):
        parts.append(_status_sentence(record))
    for kind, words in TOPICS:
        if any(word in asked for word in words):
            parts += [f"{item.name}: {c.note}" for item in record.items for c in item.coverage if c.kind == kind]
    if any(word in asked for word in ("paid", "price", "cost", "total", "amount", "how much")):
        parts.append(f"The order total was {_rupees(record.total_amount)}.")
    if not parts:  # nothing matched, or nothing is covered: give what the record holds
        parts.append(_status_sentence(record))
        parts += [f"{item.name}: {c.note}" for item in record.items for c in item.coverage]
    if record.is_sandbox:
        parts.append(SANDBOX_REMINDER)
    return " ".join(parts)


class OwnershipAgent:
    def __init__(self, llm: GeminiClient | None = None):
        self.llm = llm

    def answer(self, record: OwnershipRead, question: str, today: date) -> OwnershipAnswer:
        fallback = OwnershipAnswer(question=question, answer=template_answer(record, question), answer_source="template")
        if self.llm is None:
            return fallback

        facts = record.model_dump_json()
        try:
            generated = self.llm.generate_structured(
                OWNERSHIP_ANSWER.render(today=today.isoformat(), record=facts, question=question),
                GeneratedAnswer,
                system=OWNERSHIP_ANSWER.system,
            )
        except LLMError as exc:
            logger.warning("Ownership answer unavailable: %s", exc)
            fallback.warnings.append("The written answer is unavailable; this one is built from the order record.")
            return fallback

        invented = ungrounded_numbers(generated.answer, facts + " " + today.isoformat() + " " + fallback.answer)
        if invented:
            logger.warning("Rejected ownership answer with ungrounded numbers: %s", sorted(invented))
            fallback.warnings.append("A generated answer contained figures not in the order record, so it was replaced.")
            return fallback
        if record.is_sandbox and REAL_WORLD_CLAIM.search(generated.answer):
            logger.warning("Rejected ownership answer that described a sandbox order as real")
            fallback.warnings.append("A generated answer described the sandbox order as real, so it was replaced.")
            return fallback
        return OwnershipAnswer(question=question, answer=generated.answer, answer_source="gemini")
