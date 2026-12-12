import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.agents.decision_agent import DecisionAgent
from app.agents.intent_agent import ESSENTIAL_QUESTIONS, IntentAgent
from app.agents.research_agent import ResearchAgent
from app.agents.schemas import IntentExtraction
from app.core.errors import AppError, NotFoundError
from app.db.transaction import transaction
from app.decision.comparison import compare
from app.decision.scoring import ScoredComparison, score_comparison
from app.llm.client import GeminiClient
from app.models import CustomerRequirement, ProductComparison, ShoppingSession, User
from app.repositories.product_repository import VariantRepository
from app.schemas.assistant import RequirementsResponse
from app.schemas.decision import DecideRequest, DecisionResponse
from app.schemas.research import ResearchResponse
from app.services.catalogue_service import to_variant_with_product
from app.services.evidence_service import EvidenceService
from app.services.receipt_service import ReceiptService, build_content
from app.services.research_service import ResearchService


class AssistantService:
    def __init__(self, db: Session):
        self.db = db

    def get_session(self, user: User, session_id: uuid.UUID) -> ShoppingSession:
        session = self.db.scalar(
            select(ShoppingSession).where(ShoppingSession.id == session_id, ShoppingSession.user_id == user.id)
        )
        if session is None:  # another user's session looks the same as a missing one
            raise NotFoundError("Shopping session not found.")
        return session

    @staticmethod
    def latest(session: ShoppingSession) -> CustomerRequirement | None:
        return session.requirements[-1] if session.requirements else None

    def submit_message(
        self, user: User, message: str, session_id: uuid.UUID | None, llm: GeminiClient
    ) -> RequirementsResponse:
        session = self.get_session(user, session_id) if session_id else ShoppingSession(user_id=user.id)
        latest = self.latest(session) if session_id else None
        history = [r.raw_message for r in session.requirements if r.raw_message] if session_id else []
        previous = IntentExtraction.model_validate(latest.requirements) if latest else None

        result = IntentAgent(llm).run(message, history=history, previous=previous)

        record = CustomerRequirement(
            source="intent_agent",
            raw_message=message,
            requirements=result.requirements.model_dump(mode="json"),
            follow_up_questions=result.follow_up_questions,
            is_complete=result.is_complete,
            prompt_version=result.prompt_version,
        )
        with transaction(self.db):
            if not session_id:
                self.db.add(session)
            session.requirements.append(record)
            session.status = "ready" if result.is_complete else "collecting"
            if result.requirements.customer_type and user.profile:
                user.profile.customer_type = result.requirements.customer_type
        return RequirementsResponse(
            session_id=session.id,
            requirements=result.requirements,
            follow_up_questions=result.follow_up_questions,
            missing_essentials=result.missing_essentials,
            is_complete=result.is_complete,
            discarded=result.discarded,
            source="intent_agent",
        )

    def to_response(self, session: ShoppingSession) -> RequirementsResponse:
        latest = self.latest(session)
        if latest is None:
            raise NotFoundError("This session has no requirements yet.")
        requirements = IntentExtraction.model_validate(latest.requirements)
        missing = [k for k in ESSENTIAL_QUESTIONS if getattr(requirements, k) is None]
        return RequirementsResponse(
            session_id=session.id,
            requirements=requirements,
            follow_up_questions=latest.follow_up_questions,
            missing_essentials=missing,
            is_complete=not missing,
            source=latest.source,
        )

    def start_from_form(self, user: User, requirements: IntentExtraction) -> RequirementsResponse:
        """A session from the customer's own form, so finding a laptop works without Gemini."""
        cleaned = requirements.model_copy(update={"follow_up_questions": []})
        missing = [k for k in ESSENTIAL_QUESTIONS if getattr(cleaned, k) is None]
        session = ShoppingSession(user_id=user.id, status="ready" if not missing else "collecting")
        with transaction(self.db):
            self.db.add(session)
            session.requirements.append(
                CustomerRequirement(
                    source="customer_form",
                    raw_message=None,
                    requirements=cleaned.model_dump(mode="json"),
                    follow_up_questions=[ESSENTIAL_QUESTIONS[k] for k in missing],
                    is_complete=not missing,
                )
            )
        return self.to_response(session)

    def correct(self, user: User, session_id: uuid.UUID, requirements: IntentExtraction) -> RequirementsResponse:
        session = self.get_session(user, session_id)
        cleaned = requirements.model_copy(update={"follow_up_questions": []})
        missing = [k for k in ESSENTIAL_QUESTIONS if getattr(cleaned, k) is None]
        questions = [ESSENTIAL_QUESTIONS[k] for k in missing]
        with transaction(self.db):
            session.requirements.append(
                CustomerRequirement(
                    source="customer_edit",
                    raw_message=None,
                    requirements=cleaned.model_dump(mode="json"),
                    follow_up_questions=questions,
                    is_complete=not missing,
                )
            )
            session.status = "ready" if not missing else "collecting"
        return self.to_response(session)

    def research(self, user: User, session_id: uuid.UUID, llm: GeminiClient | None) -> ResearchResponse:
        session = self.get_session(user, session_id)
        current = self.to_response(session)
        if not current.is_complete:
            raise AppError(
                "NIRNAY needs your budget and main use before it can research laptops.",
                code="requirements_incomplete",
            )
        outcome = ResearchAgent(ResearchService(self.db), llm).run(current.requirements)
        with transaction(self.db):
            session.status = "researched"
        return ResearchResponse(
            session_id=str(session.id),
            research=outcome.research,
            summary=outcome.summary.summary if outcome.summary else None,
            gaps=outcome.summary.gaps if outcome.summary else [],
            summary_status=outcome.summary_status,
            warnings=outcome.warnings,
        )

    def _scored(self, user: User, session_id: uuid.UUID, variant_ids: list[uuid.UUID]):
        session = self.get_session(user, session_id)
        requirements = self.to_response(session).requirements
        if len(set(variant_ids)) != len(variant_ids):
            raise AppError("Choose different laptops to compare.", code="duplicate_variants")
        repo = VariantRepository(self.db)
        variants = []
        for variant_id in variant_ids:
            variant = repo.get_with_product(variant_id)
            if variant is None:
                raise NotFoundError("One of the chosen laptop configurations does not exist.")
            variants.append(to_variant_with_product(variant))
        evidence = EvidenceService(self.db)
        ledgers = {str(v.id): evidence.ledger(v.id) for v in variants}
        statuses = {vid: {c.claim: c.status for c in ledger.claims} for vid, ledger in ledgers.items()}
        scored = score_comparison(requirements, variants, compare(requirements, variants), statuses)
        return session, requirements, variants, ledgers, scored

    def compare(self, user: User, session_id: uuid.UUID, variant_ids: list[uuid.UUID]) -> ScoredComparison:
        session, _, _, _, result = self._scored(user, session_id, variant_ids)
        with transaction(self.db):
            self.db.add(
                ProductComparison(
                    session_id=session.id,
                    variant_ids=[str(v) for v in variant_ids],
                    result=result.model_dump(mode="json"),
                )
            )
        return result

    def decide(self, user: User, session_id: uuid.UUID, request: DecideRequest, llm: GeminiClient | None) -> DecisionResponse:
        session, requirements, variants, ledgers, scored = self._scored(user, session_id, request.variant_ids)
        statuses = {vid: {c.claim: c.status for c in ledger.claims} for vid, ledger in ledgers.items()}
        selected = str(request.selected_variant_id) if request.selected_variant_id else None
        outcome = DecisionAgent(llm).run(requirements, variants, scored, statuses, selected)
        content = build_content(requirements, variants, scored, ledgers, outcome)
        with transaction(self.db):
            session.status = "decided"
        receipt = ReceiptService(self.db).save(user, session.id, content)
        return DecisionResponse(
            session_id=str(session.id),
            receipt_id=str(receipt.id),
            verdict=outcome.verdict,
            explanation=outcome.explanation,
            explanation_source=outcome.explanation_source,
            warnings=outcome.warnings,
            comparison=scored,
        )
