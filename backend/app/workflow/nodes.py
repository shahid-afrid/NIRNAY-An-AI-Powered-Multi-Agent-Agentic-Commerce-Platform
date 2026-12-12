"""Agent nodes for the LangGraph workflow. Each node calls the same services the step-by-step
endpoints use, so a journey and a manual step always give the same result."""

import uuid

from sqlalchemy.orm import Session

from app.core.errors import AppError
from app.llm.client import GeminiClient
from app.models import User
from app.services.assistant_service import AssistantService
from app.workflow.state import JourneyState


class AgentNodes:
    def __init__(self, db: Session, user: User, llm: GeminiClient | None):
        self.service = AssistantService(db)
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
