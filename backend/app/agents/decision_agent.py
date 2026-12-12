"""Decision Agent: computes the verdict with fixed rules, then explains it.

The verdict, score and reasons come from app.decision. Gemini, when configured, only writes the
explanation, and an explanation that names a number not in the facts is replaced by a plain
template built from the same facts.
"""

import json
import logging
import re
from dataclasses import dataclass, field

from app.agents.grounding import ungrounded_numbers
from app.agents.prompts import DECISION_EXPLANATION
from app.agents.schemas import DecisionExplanation, IntentExtraction
from app.decision.scoring import ScoredComparison
from app.decision.verdict import VerdictResult, decide
from app.llm.client import GeminiClient
from app.llm.errors import LLMError
from app.schemas.product import VariantWithProduct

logger = logging.getLogger(__name__)

TEMPLATES = {
    "BUY": (
        "This laptop fits what you asked for.",
        "It meets the needs you stated, and its price and key specifications are backed by sources.",
    ),
    "WAIT": (
        "This laptop could fit. Check the open points first.",
        "It may suit you, but some facts that matter for this decision are not confirmed yet.",
    ),
    "ALTERNATIVE": (
        "Another laptop you compared fits you better.",
        "Among the laptops you compared, another one meets your needs with fewer problems.",
    ),
    "AVOID": (
        "This laptop does not fit what you asked for.",
        "It misses something you said you need, and none of the laptops compared avoids that.",
    ),
}


VERDICT_WORDS = {"BUY": "buy", "WAIT": "wait", "ALTERNATIVE": "alternative", "AVOID": "avoid"}


def contradicts(verdict: str, headline: str) -> bool:
    """A headline that names a different verdict would mislead, even if the stored verdict is right."""
    words = set(re.findall(r"[a-z]+", headline.lower()))
    return any(word in words for v, word in VERDICT_WORDS.items() if v != verdict)


def decision_facts(verdict: VerdictResult, scored: ScoredComparison) -> str:
    selected = next(s for s in scored.scores if s.variant_id == verdict.selected_variant_id)
    row = next(c for c in scored.candidates if c.variant_id == verdict.selected_variant_id)
    return json.dumps({
        "verdict": verdict.verdict,
        "laptop": row.name,
        "alternative": verdict.alternative_sku,
        "score_out_of_100": str(verdict.score),
        "confidence": verdict.confidence,
        "reasons": [r.detail for r in verdict.reasons],
        "requirement_checks": [f"{c.label}: {c.status} ({c.actual}, target {c.target})" for c in row.checks],
        "advantages": row.advantages,
        "disadvantages": row.disadvantages,
        "limitations": [item.reason for item in selected.limitations],
        "missing_evidence": verdict.missing_evidence,
    }, ensure_ascii=False)


def template_explanation(verdict: VerdictResult, scored: ScoredComparison) -> DecisionExplanation:
    row = next(c for c in scored.candidates if c.variant_id == verdict.selected_variant_id)
    headline, why = TEMPLATES[verdict.verdict]
    return DecisionExplanation(
        headline=headline,
        why=why,
        compromises=row.disadvantages[:6],
        missing_information=verdict.missing_evidence[:8],
    )


@dataclass
class DecisionAgentResult:
    verdict: VerdictResult
    explanation: DecisionExplanation
    explanation_source: str  # gemini | template
    warnings: list[str] = field(default_factory=list)


class DecisionAgent:
    def __init__(self, llm: GeminiClient | None = None):
        self.llm = llm

    def run(
        self,
        requirements: IntentExtraction,
        variants: list[VariantWithProduct],
        scored: ScoredComparison,
        claim_statuses: dict[str, dict[str, str]],
        selected_variant_id: str | None = None,
    ) -> DecisionAgentResult:
        verdict = decide(variants, scored, claim_statuses, selected_variant_id)
        fallback = DecisionAgentResult(verdict, template_explanation(verdict, scored), "template")
        if self.llm is None:
            return fallback

        facts = decision_facts(verdict, scored)
        req_text = requirements.model_dump_json(exclude_none=True)
        try:
            explanation = self.llm.generate_structured(
                DECISION_EXPLANATION.render(requirements=req_text, result=facts, evidence=json.dumps(verdict.missing_evidence)),
                DecisionExplanation,
                system=DECISION_EXPLANATION.system,
            )
        except LLMError as exc:
            logger.warning("Decision explanation unavailable: %s", exc)
            fallback.warnings.append("The written explanation is unavailable; this one is built from the same facts.")
            return fallback

        text = " ".join([explanation.headline, explanation.why, *explanation.compromises, *explanation.missing_information])
        invented = ungrounded_numbers(text, facts + req_text)
        if invented:
            logger.warning("Rejected decision explanation with ungrounded numbers: %s", sorted(invented))
            fallback.warnings.append("A generated explanation contained figures not in the facts, so it was replaced.")
            return fallback
        if contradicts(verdict.verdict, explanation.headline):
            logger.warning("Rejected decision explanation whose headline contradicts %s", verdict.verdict)
            fallback.warnings.append("A generated explanation did not match the verdict, so it was replaced.")
            return fallback
        return DecisionAgentResult(verdict, explanation, "gemini")
