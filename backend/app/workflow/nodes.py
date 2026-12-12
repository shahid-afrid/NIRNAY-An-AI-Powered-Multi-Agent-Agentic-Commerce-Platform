"""Agent nodes for the LangGraph workflow. Each node calls the same services the step-by-step
endpoints use, so a journey and a manual step always give the same result."""

import uuid

from sqlalchemy.orm import Session

from app.agents.shopping_agent import ShoppingAgent
from app.core.errors import AppError
from app.llm.client import GeminiClient
from app.models import User
from app.schemas.decision import DecideRequest
from app.services.assistant_service import AssistantService
from app.services.checkout_service import CheckoutService
from app.services.order_service import OrderService
from app.workflow.state import JourneyState

MAX_DECISION_CANDIDATES = 4
# What the customer can sensibly do after each verdict. The UI offers these; nothing is automatic.
NEXT_ACTIONS = {
    "BUY": ["add_to_cart", "compare_more"],
    "WAIT": ["check_again_later", "compare_more"],
    "ALTERNATIVE": ["decide_on_alternative", "keep_my_choice"],
    "AVOID": ["change_requirements", "compare_more"],
}


class AgentNodes:
    def __init__(self, db: Session, user: User, llm: GeminiClient | None):
        self.service = AssistantService(db)
        self.shopper = ShoppingAgent(db)
        self.checkout_service = CheckoutService(db)
        self.orders = OrderService(db)
        self.user = user
        self.llm = llm

    def _session_id(self, state: JourneyState) -> uuid.UUID | None:
        return uuid.UUID(state["session_id"]) if state.get("session_id") else None

    def intent(self, state: JourneyState) -> dict:
        session_id = self._session_id(state)
        message = state.get("message")
        if message:
            if self.llm is None:
                raise AppError(
                    "NIRNAY cannot read free-text requests right now. Fill in your needs on the form instead.",
                    code="ai_unavailable",
                )
            result = self.service.submit_message(self.user, message, session_id, self.llm)
        elif session_id:
            result = self.service.to_response(self.service.get_session(self.user, session_id))
        else:
            return {"awaiting": "requirements", "_detail": "No request yet"}

        update = {
            "session_id": str(result.session_id),
            "message": None,
            "requirements": result.requirements.model_dump(mode="json"),
            "requirements_complete": result.is_complete,
            "follow_up_questions": result.follow_up_questions,
            # New or changed requirements make earlier research and decisions stale.
            "research": {},
            "decision": {},
        }
        if not result.is_complete:
            update["awaiting"] = "requirements"
            update["_detail"] = f"Missing: {', '.join(result.missing_essentials)}"
        else:
            update["_detail"] = "Requirements complete"
        return update

    def research(self, state: JourneyState) -> dict:
        result = self.service.research(self.user, self._session_id(state), self.llm)
        found = len(result.research.candidates)
        update = {"research": result.model_dump(mode="json"), "_detail": f"{found} laptops fit"}
        if found == 0:
            # Honest dead end: nothing in the catalogue fits, so ask the customer to adjust.
            update["awaiting"] = "change_requirements"
        return update

    def decision(self, state: JourneyState) -> dict:
        chosen = state.get("variant_ids") or []
        if not chosen:
            # No laptops picked: decide among the best research matches, in research order.
            candidates = state.get("research", {}).get("research", {}).get("candidates", [])
            chosen = [c["variant"]["id"] for c in candidates[:MAX_DECISION_CANDIDATES]]
        if not chosen:
            return {"awaiting": "change_requirements", "_detail": "Nothing to decide on"}
        request = DecideRequest(variant_ids=chosen, selected_variant_id=state.get("selected_variant_id"))
        result = self.service.decide(self.user, self._session_id(state), request, self.llm)
        verdict = result.verdict
        return {
            "decision": result.model_dump(mode="json"),
            "receipt_id": result.receipt_id,
            "selected_variant_id": verdict.selected_variant_id,
            "next_actions": NEXT_ACTIONS[verdict.verdict],
            "_detail": f"{verdict.verdict} for {verdict.selected_sku} ({verdict.score}/100)",
        }

    def shopping(self, state: JourneyState) -> dict:
        decision = state.get("decision") or {}
        verdict = decision.get("verdict", {})
        if verdict.get("verdict") != "BUY" and not state.get("confirmed_despite_verdict"):
            # NIRNAY never pushes a laptop it did not recommend. The customer can still choose it.
            return {
                "awaiting": "confirm_despite_verdict",
                "_detail": f"Verdict is {verdict.get('verdict', 'missing')}; waiting for the customer",
            }
        receipt_id = state.get("receipt_id")
        variant_id = uuid.UUID(verdict["selected_variant_id"])
        cart = self.shopper.add(self.user, variant_id, uuid.UUID(receipt_id) if receipt_id else None)
        insight = self.shopper.insight(variant_id)
        return {
            "cart": {**cart.model_dump(mode="json"), "price_insight": insight.model_dump(mode="json")},
            "_detail": f"{verdict['selected_sku']} in cart; price {insight.status.replace('_', ' ')}",
        }

    def checkout(self, state: JourneyState) -> dict:
        summary = self.checkout_service.prepare(self.user)
        # The journey never places an order. It stops here for the customer's explicit approval.
        awaiting = "resolve_checkout_issues" if summary.blockers else "approval"
        return {
            "checkout": summary.model_dump(mode="json"),
            "awaiting": awaiting,
            "_detail": f"{len(summary.lines)} items; {len(summary.blockers)} blockers",
        }

    def ownership(self, state: JourneyState) -> dict:
        orders = self.orders.recent(self.user)
        overview = [
            {
                "order_id": str(o.id),
                "status": o.status,
                "is_sandbox": o.is_sandbox,
                "total_amount": str(o.total_amount),
                "placed_at": o.created_at.isoformat(),
                "items": [{"name": i.variant_name_snapshot, "quantity": i.quantity} for i in o.items],
            }
            for o in orders
        ]
        return {"ownership": {"orders": overview}, "_detail": f"{len(overview)} orders"}
