import pytest

from app.core.errors import AppError
from app.workflow.graph import build_workflow
from app.workflow.routing import END, next_stage


def agents(*names, calls=None):
    calls = calls if calls is not None else []

    def make(name):
        def node(state):
            calls.append(name)
            return {
                "intent": {"requirements": {"primary_use": "programming"}, "requirements_complete": True, "message": None},
                "research": {"research": {"candidates": ["a"]}},
                "decision": {"decision": {"verdict": "WAIT"}},
                "shopping": {"cart": {"items": 1}},
                "checkout": {"awaiting": "approval"},
                "ownership": {"ownership": {"warranty": "known"}},
            }[name]
        return node

    return {name: make(name) for name in names}, calls


ALL = ("intent", "research", "decision", "shopping", "checkout", "ownership")


def test_decide_runs_only_the_agents_it_needs():
    nodes, calls = agents(*ALL)
    result = build_workflow(nodes).invoke({"goal": "decide", "message": "coding laptop under 70k", "steps": []})
    assert calls == ["intent", "research", "decision"]
    assert [s["agent"] for s in result["steps"]] == calls
    assert all(s["status"] == "completed" for s in result["steps"])


def test_returning_customer_does_not_repeat_finished_stages():
    nodes, calls = agents(*ALL)
    state = {"goal": "decide", "requirements": {"primary_use": "gaming"}, "research": {"candidates": []}, "steps": []}
    build_workflow(nodes).invoke(state)
    assert calls == ["decision"]


def test_buying_stops_for_customer_approval():
    nodes, calls = agents(*ALL)
    state = {"goal": "buy", "requirements": {"x": 1}, "research": {"y": 1}, "decision": {"verdict": "BUY"}, "steps": []}
    result = build_workflow(nodes).invoke(state)
    assert calls == ["shopping", "checkout"]
    assert result["awaiting"] == "approval" and "order" not in result


def test_tracking_an_order_runs_only_ownership():
    nodes, calls = agents(*ALL)
    build_workflow(nodes).invoke({"goal": "track", "order": {"id": "o1"}, "steps": []})
    assert calls == ["ownership"]
    assert next_stage({"goal": "track", "steps": []}) == "ownership"
    assert next_stage({"goal": "track", "ownership": {"orders": []}, "steps": []}) == END


def test_a_failing_agent_stops_the_run_with_a_clear_error():
    nodes, calls = agents(*ALL)

    def broken_research(state):
        raise AppError("The catalogue is unavailable.", code="catalogue_unavailable")

    nodes["research"] = broken_research
    result = build_workflow(nodes).invoke({"goal": "decide", "message": "hi", "steps": []})
    assert calls == ["intent"]
    assert result["error"] == {"agent": "research", "code": "catalogue_unavailable", "message": "The catalogue is unavailable."}
    assert [(s["agent"], s["status"]) for s in result["steps"]] == [("intent", "completed"), ("research", "failed")]


def test_unexpected_errors_are_not_leaked():
    def crash(state):
        raise RuntimeError("database password is hunter2")

    result = build_workflow({"intent": crash}).invoke({"goal": "decide", "message": "hi", "steps": []})
    assert "hunter2" not in str(result)
    assert result["error"]["code"] == "agent_failed"


def test_waiting_for_the_customer_ends_the_run():
    nodes, calls = agents(*ALL)
    build_workflow(nodes).invoke({"goal": "decide", "awaiting": "requirements", "steps": []})
    assert calls == []


def test_unknown_stage_is_rejected():
    with pytest.raises(ValueError):
        build_workflow({"payment": lambda s: {}})
