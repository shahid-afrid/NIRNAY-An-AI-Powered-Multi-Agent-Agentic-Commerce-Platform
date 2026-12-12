"""Builds the LangGraph workflow from agent nodes.

Every node is wrapped so its run is recorded in `steps` and an exception becomes a structured
`error` in the state (stopping the run) instead of a crash halfway through a journey.
"""

import logging
import time
from collections.abc import Callable, Mapping
from datetime import UTC, datetime

from langgraph.graph import END, START, StateGraph

from app.core.errors import AppError
from app.workflow.routing import ORDER, next_stage
from app.workflow.state import JourneyState

logger = logging.getLogger(__name__)

Node = Callable[[JourneyState], dict]


def tracked(name: str, node: Node) -> Node:
    def run(state: JourneyState) -> dict:
        started = datetime.now(UTC)
        clock = time.perf_counter()
        try:
            update = node(state) or {}
            status, detail, error = "completed", update.pop("_detail", ""), None
        except AppError as exc:
            update, status, detail = {}, "failed", exc.message
            error = {"agent": name, "code": exc.code, "message": exc.message}
        except Exception:
            logger.exception("Agent %s failed", name)
            update, status, detail = {}, "failed", "Unexpected error"
            error = {"agent": name, "code": "agent_failed", "message": f"The {name} step failed. Please try again."}
        step = {
            "agent": name,
            "status": status,
            "started_at": started.isoformat(),
            "duration_ms": round((time.perf_counter() - clock) * 1000),
            "detail": detail,
        }
        return {**update, "steps": [step], **({"error": error} if error else {})}

    return run


def build_workflow(nodes: Mapping[str, Node]):
    """Compile a graph with the given agents. Stages without a node are simply not reachable."""
    unknown = set(nodes) - set(ORDER)
    if unknown:
        raise ValueError(f"Unknown workflow stages: {sorted(unknown)}")

    def route(state: JourneyState) -> str:
        stage = next_stage(state)
        return stage if stage in nodes else END

    graph = StateGraph(JourneyState)
    for name, node in nodes.items():
        graph.add_node(name, tracked(name, node))
    targets = {name: name for name in nodes} | {END: END}
    graph.add_conditional_edges(START, route, targets)
    for name in nodes:
        graph.add_conditional_edges(name, route, targets)
    return graph.compile()
