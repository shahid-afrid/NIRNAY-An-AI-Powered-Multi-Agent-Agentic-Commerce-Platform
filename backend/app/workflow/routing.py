"""Which agent runs next. Only the agents a request needs are run, in journey order.

The router looks at what the state already holds, so a customer who returns to a session does not
repeat finished stages, and a stage that needs the customer (an answer, a choice, an approval)
stops the run with `awaiting` set instead of guessing.
"""

from app.workflow.state import JourneyState

END = "__end__"
ORDER = ("intent", "research", "decision", "shopping", "checkout", "ownership")
GOAL_LAST_STAGE = {"decide": "decision", "buy": "checkout", "track": "ownership"}


def _ran(state: JourneyState) -> set[str]:
    return {step["agent"] for step in state.get("steps", [])}


def needed(state: JourneyState, stage: str) -> bool:
    """Whether `stage` still has work to do for this state."""
    if stage == "intent":
        return bool(state.get("message")) or not state.get("requirements")
    if stage == "research":
        return not state.get("research")
    if stage == "decision":
        return not state.get("decision")
    if stage == "shopping":
        return not state.get("cart")
    if stage == "checkout":
        return not state.get("order")
    if stage == "ownership":
        return not state.get("ownership")
    raise ValueError(f"Unknown stage {stage}")


def next_stage(state: JourneyState) -> str:
    if state.get("error") or state.get("awaiting"):
        return END
    goal = state.get("goal", "decide")
    if goal == "track":
        # Tracking an order needs nothing from the earlier stages.
        return "ownership" if "ownership" not in _ran(state) and needed(state, "ownership") else END
    last = ORDER.index(GOAL_LAST_STAGE[goal])
    ran = _ran(state)
    for stage in ORDER[: last + 1]:
        if stage in ran:
            continue
        if needed(state, stage):
            return stage
    return END
