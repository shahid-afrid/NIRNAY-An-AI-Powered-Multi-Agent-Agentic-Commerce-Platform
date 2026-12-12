"""Shared state passed between agents in the LangGraph workflow.

Each agent reads what it needs and returns only the keys it changes. `steps` is append-only: a
record of which agents ran, in order, and how each one ended.
"""

import operator
from typing import Annotated, Literal, TypedDict

Stage = Literal["intent", "research", "decision", "shopping", "checkout", "ownership"]
Goal = Literal["decide", "buy", "track"]
StepStatus = Literal["completed", "failed", "skipped"]


class StepRecord(TypedDict):
    agent: str
    status: StepStatus
    started_at: str
    duration_ms: int
    detail: str


class JourneyState(TypedDict, total=False):
    # Who and where
    user_id: str
    session_id: str
    goal: Goal
    message: str | None
    # Intent
    requirements: dict
    requirements_complete: bool
    follow_up_questions: list[str]
    # Research and decision
    research: dict
    variant_ids: list[str]
    selected_variant_id: str | None
    decision: dict
    receipt_id: str | None
    next_actions: list[str]
    # Shopping, checkout, ownership
    confirmed_despite_verdict: bool
    cart: dict
    checkout: dict
    approved: bool
    order: dict
    ownership: dict
    # Control
    awaiting: str | None  # what NIRNAY needs from the customer before it can go on
    error: dict | None
    steps: Annotated[list[StepRecord], operator.add]
