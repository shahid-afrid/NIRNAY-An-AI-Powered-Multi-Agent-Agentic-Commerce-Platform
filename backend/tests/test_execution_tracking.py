from app.models import AgentExecutionLog
from tests.fakes.llm import ScriptedLLM
from tests.test_journey import SLOW, add_laptops, sign_in, use_llm


def test_every_journey_step_is_recorded(client, db):
    add_laptops(db)
    headers = sign_in(client)
    use_llm(ScriptedLLM({"primary_use": "programming", "budget_max_inr": 70000}, SLOW, SLOW))
    body = client.post("/api/v1/assistant/journey", headers=headers, json={"message": "Coding laptop under 70k"}).json()

    logs = db.query(AgentExecutionLog).order_by(AgentExecutionLog.started_at).all()
    assert [log.agent for log in logs] == ["intent", "research", "decision"]
    assert {str(log.run_id) for log in logs} == {body["run_id"]}
    assert all(str(log.session_id) == body["session_id"] and log.status == "completed" for log in logs)

    activity = client.get(f"/api/v1/assistant/sessions/{body['session_id']}/activity", headers=headers).json()
    assert [a["agent"] for a in activity] == ["decision", "research", "intent"]
    assert activity[0]["detail"].startswith("WAIT for LEN-16")


def test_failures_are_recorded_with_their_code(client, db):
    headers = sign_in(client)
    use_llm(None)
    body = client.post("/api/v1/assistant/journey", headers=headers, json={"message": "Coding laptop 70k"}).json()
    log = db.query(AgentExecutionLog).one()
    assert log.agent == "intent" and log.status == "failed" and log.error_code == "ai_unavailable"
    assert log.session_id is None and str(log.run_id) == body["run_id"]


def test_activity_is_private(client, db):
    add_laptops(db)
    headers = sign_in(client)
    use_llm(ScriptedLLM({"primary_use": "programming", "budget_max_inr": 70000}, SLOW, SLOW))
    session_id = client.post("/api/v1/assistant/journey", headers=headers,
                             json={"message": "Coding laptop under 70k"}).json()["session_id"]
    client.post("/api/v1/auth/register", json={"email": "x@example.com", "full_name": "Xavier", "password": "another9x"})
    token = client.post("/api/v1/auth/login", json={"email": "x@example.com", "password": "another9x"}).json()["access_token"]
    response = client.get(f"/api/v1/assistant/sessions/{session_id}/activity", headers={"Authorization": f"Bearer {token}"})
    assert response.status_code == 404
