"""All agent prompts, by agent. Bump a prompt's version whenever its wording changes."""

from app.agents.prompts.base import PromptTemplate
from app.agents.prompts.decision import DECISION_EXPLANATION
from app.agents.prompts.intent import INTENT_EXTRACTION
from app.agents.prompts.research import RESEARCH_SUMMARY

PROMPTS: dict[str, PromptTemplate] = {p.name: p for p in (INTENT_EXTRACTION, RESEARCH_SUMMARY, DECISION_EXPLANATION)}

__all__ = ["DECISION_EXPLANATION", "INTENT_EXTRACTION", "PROMPTS", "RESEARCH_SUMMARY", "PromptTemplate"]
