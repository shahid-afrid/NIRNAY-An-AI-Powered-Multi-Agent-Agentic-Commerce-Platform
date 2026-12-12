"""Intent Agent: turns a shopper's message into validated, structured requirements.

Gemini extracts; this module decides. A budget the shopper never wrote is discarded, nothing
unsaid is filled in, and the agent asks for budget and main use when either is missing.
"""

import logging
from dataclasses import dataclass, field

from app.agents.budget import budget_is_stated
from app.agents.prompts import INTENT_EXTRACTION
from app.agents.schemas import IntentExtraction
from app.llm.client import GeminiClient

logger = logging.getLogger(__name__)

ESSENTIAL_QUESTIONS = {
    "budget_max_inr": "What is the most you want to spend, in rupees?",
    "primary_use": "What will you mostly use the laptop for (for example coding, gaming or college work)?",
}
QUESTION_KEYWORDS = {
    "budget_max_inr": ("budget", "spend", "rupee", "price"),
    "primary_use": ("use", "for what", "mostly"),
}


@dataclass
class IntentResult:
    requirements: IntentExtraction
    follow_up_questions: list[str]
    missing_essentials: list[str]
    discarded: list[str] = field(default_factory=list)
    prompt_version: str = f"{INTENT_EXTRACTION.name}@{INTENT_EXTRACTION.version}"

    @property
    def is_complete(self) -> bool:
        return not self.missing_essentials


def merge(previous: IntentExtraction | None, new: IntentExtraction) -> IntentExtraction:
    """Later answers fill or replace earlier ones; an unsaid field never erases a known one."""
    if previous is None:
        return new
    merged = previous.model_dump()
    for key, value in new.model_dump().items():
        if key == "follow_up_questions":
            continue
        if value not in (None, []):
            merged[key] = value
    merged["follow_up_questions"] = new.follow_up_questions
    return IntentExtraction.model_validate(merged)


class IntentAgent:
    def __init__(self, llm: GeminiClient):
        self.llm = llm

    def run(self, message: str, *, history: list[str] | None = None, previous: IntentExtraction | None = None) -> IntentResult:
        history = history or []
        prompt = INTENT_EXTRACTION.render(
            previous="\n".join(f"- {m}" for m in history) or "(none)",
            message=message,
        )
        extracted = self.llm.generate_structured(prompt, IntentExtraction, system=INTENT_EXTRACTION.system)

        discarded = []
        if extracted.budget_max_inr is not None and not budget_is_stated(extracted.budget_max_inr, [message, *history]):
            logger.info("Discarding budget %s: not stated by the shopper", extracted.budget_max_inr)
            discarded.append("budget_max_inr")
            extracted = extracted.model_copy(update={"budget_max_inr": None})

        requirements = merge(previous, extracted)
        missing = [k for k in ESSENTIAL_QUESTIONS if getattr(requirements, k) is None]
        questions = list(requirements.follow_up_questions)
        for key in missing:
            already_asked = any(word in q.lower() for q in questions for word in QUESTION_KEYWORDS[key])
            if not already_asked:
                questions.insert(0, ESSENTIAL_QUESTIONS[key])
        return IntentResult(
            requirements=requirements,
            follow_up_questions=questions[:3],
            missing_essentials=missing,
            discarded=discarded,
        )
