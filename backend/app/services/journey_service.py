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
        workflow = build_workflow({"intent": nodes.intent, "research": nodes.research})
        state = workflow.invoke({
            "user_id": str(user.id),
            "session_id": str(request.session_id) if request.session_id else None,
            "goal": request.goal,
            "message": request.message,
            "steps": [],
        })
        return JourneyResponse(
            session_id=state.get("session_id"),
            goal=request.goal,
            requirements=state.get("requirements") or None,
            requirements_complete=bool(state.get("requirements_complete")),
            follow_up_questions=state.get("follow_up_questions", []),
            research=state.get("research") or None,
            awaiting=state.get("awaiting"),
            error=state.get("error"),
            steps=state["steps"],
        )
