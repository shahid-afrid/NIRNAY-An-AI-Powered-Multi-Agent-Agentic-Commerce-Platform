"""Runs a customer request through the LangGraph workflow and reports what happened."""

from sqlalchemy.orm import Session

from app.llm.client import GeminiClient
from app.models import User
from app.schemas.journey import JourneyRequest, JourneyResponse
from app.workflow.graph import build_workflow
from app.workflow.nodes import AgentNodes


class JourneyService:
    def __init__(self, db: Session):
        self.db = db

    def run(self, user: User, request: JourneyRequest, llm: GeminiClient | None) -> JourneyResponse:
        nodes = AgentNodes(self.db, user, llm)
        workflow = build_workflow({
            "intent": nodes.intent,
            "research": nodes.research,
            "decision": nodes.decision,
            "shopping": nodes.shopping,
            "checkout": nodes.checkout,
            "ownership": nodes.ownership,
        })
        state = workflow.invoke({
            "user_id": str(user.id),
            "session_id": str(request.session_id) if request.session_id else None,
            "goal": request.goal,
            "message": request.message,
            "variant_ids": [str(v) for v in request.variant_ids],
            "selected_variant_id": str(request.selected_variant_id) if request.selected_variant_id else None,
            "confirmed_despite_verdict": request.confirm_despite_verdict,
            "steps": [],
        })
        return JourneyResponse(
            session_id=state.get("session_id"),
            goal=request.goal,
            requirements=state.get("requirements") or None,
            requirements_complete=bool(state.get("requirements_complete")),
            follow_up_questions=state.get("follow_up_questions", []),
            research=state.get("research") or None,
            decision=state.get("decision") or None,
            receipt_id=state.get("receipt_id"),
            next_actions=state.get("next_actions", []),
            cart=state.get("cart") or None,
            checkout=state.get("checkout") or None,
            ownership=state.get("ownership") or None,
            awaiting=state.get("awaiting"),
            error=state.get("error"),
            steps=state["steps"],
        )
