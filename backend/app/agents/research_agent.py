"""Research Agent: runs catalogue research and, when Gemini is available, a plain summary.

The candidates always come from the research service. Gemini only describes them; a summary that
mentions a number not present in the research facts is rejected rather than shown.
"""

import json
import logging
from dataclasses import dataclass, field

from app.agents.grounding import ungrounded_numbers
from app.agents.prompts import RESEARCH_SUMMARY
from app.agents.schemas import IntentExtraction, ResearchSummary
from app.llm.client import GeminiClient
from app.llm.errors import LLMError
from app.schemas.research import ResearchResult
from app.services.research_service import ResearchService

logger = logging.getLogger(__name__)


def research_facts(result: ResearchResult) -> str:
    """Compact, authoritative description of the candidates given to the model."""
    rows = []
    for c in result.candidates:
        v = c.variant
        rows.append({
            "laptop": f"{v.brand} {v.family} {v.model} ({v.variant_name})",
            "price_inr": str(v.listed_price) if v.listed_price is not None else "unknown",
            "price_fit": c.price_fit,
            "ram_gb": v.ram_gb, "storage_gb": v.storage_gb, "gpu": v.gpu, "processor": v.processor,
            "weight_kg": str(v.weight_kg) if v.weight_kg is not None else None,
            "battery_wh": str(v.battery_wh) if v.battery_wh is not None else None,
            "missing": c.missing, "conflicting": c.conflicts, "outdated": c.outdated,
        })
    return json.dumps({"candidates": rows, "excluded": result.excluded, "notes": result.notes}, ensure_ascii=False)


@dataclass
class ResearchAgentResult:
    research: ResearchResult
    summary: ResearchSummary | None = None
    summary_status: str = "not_requested"  # generated | unavailable | rejected | not_requested
    warnings: list[str] = field(default_factory=list)


class ResearchAgent:
    def __init__(self, research: ResearchService, llm: GeminiClient | None = None):
        self.research_service = research
        self.llm = llm

    def run(self, requirements: IntentExtraction) -> ResearchAgentResult:
        research = self.research_service.research(requirements)
        result = ResearchAgentResult(research=research)
        if self.llm is None or not research.candidates:
            result.summary_status = "unavailable" if self.llm is None else "not_requested"
            return result

        facts = research_facts(research)
        req_text = requirements.model_dump_json(exclude_none=True)
        try:
            summary = self.llm.generate_structured(
                RESEARCH_SUMMARY.render(requirements=req_text, candidates=facts),
                ResearchSummary,
                system=RESEARCH_SUMMARY.system,
            )
        except LLMError as exc:
            logger.warning("Research summary unavailable: %s", exc)
            result.summary_status = "unavailable"
            result.warnings.append("The written summary is unavailable; the research results below are complete.")
            return result

        invented = ungrounded_numbers(summary.summary + " " + " ".join(summary.gaps), facts + req_text)
        if invented:
            logger.warning("Rejected research summary with ungrounded numbers: %s", sorted(invented))
            result.summary_status = "rejected"
            result.warnings.append("A generated summary contained figures not in the research, so it was not shown.")
            return result
        result.summary = summary
        result.summary_status = "generated"
        return result
