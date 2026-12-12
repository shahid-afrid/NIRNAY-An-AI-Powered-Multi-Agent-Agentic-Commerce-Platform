"""Runs a customer request through the LangGraph workflow, records every step, and reports
what happened."""

import uuid
from datetime import datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.transaction import transaction
from app.llm.client import GeminiClient
from app.models import AgentExecutionLog, User
from app.schemas.journey import ActivityStep, JourneyRequest, JourneyResponse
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
        run_id = uuid.uuid4()
        self.record(user, state, run_id)
        return JourneyResponse(
            run_id=str(run_id),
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

    def record(self, user: User, state: dict, run_id: uuid.UUID) -> None:
        session_id = uuid.UUID(state["session_id"]) if state.get("session_id") else None
        error = state.get("error") or {}
        with transaction(self.db):
            for step in state["steps"]:
                self.db.add(AgentExecutionLog(
                    user_id=user.id,
                    session_id=session_id,
                    run_id=run_id,
                    agent=step["agent"],
                    status=step["status"],
                    started_at=datetime.fromisoformat(step["started_at"]),
                    duration_ms=step["duration_ms"],
                    detail=step["detail"][:300],
                    error_code=error.get("code") if step["status"] == "failed" else None,
                ))

    def activity(self, session_id: uuid.UUID) -> list[ActivityStep]:
        logs = self.db.scalars(
            select(AgentExecutionLog)
            .where(AgentExecutionLog.session_id == session_id)
            .order_by(AgentExecutionLog.started_at.desc())
        )
        return [ActivityStep.model_validate(log) for log in logs]
