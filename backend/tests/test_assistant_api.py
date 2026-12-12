from app.llm.client import get_llm_client
from app.llm.errors import LLMTimeoutError
from app.main import app
from app.models import CustomerRequirement, User
from tests.fakes.llm import ScriptedLLM


def login(client, email="kabir@example.com"):
    client.post("/api/v1/auth/register", json={"email": email, "full_name": "Kabir Shah", "password": "notes4ml"})
    token = client.post("/api/v1/auth/login", json={"email": email, "password": "notes4ml"}).json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def use_llm(llm):
    app.dependency_overrides[get_llm_client] = lambda: llm


def test_conversation_is_stored_and_continued(client, db):
    headers = login(client)
    use_llm(ScriptedLLM({"primary_use": "programming", "customer_type": "cs_student"}, {"budget_max_inr": 65000}))

    first = client.post("/api/v1/assistant/intent", headers=headers, json={"message": "laptop for coding, I'm in CSE"}).json()
    assert first["is_complete"] is False and first["missing_essentials"] == ["budget_max_inr"]

    second = client.post(
        "/api/v1/assistant/intent", headers=headers,
        json={"message": "I can spend 65k", "session_id": first["session_id"]},
    ).json()
    assert second["is_complete"] is True
    assert second["requirements"]["primary_use"] == "programming"
    assert db.query(CustomerRequirement).count() == 2
    assert db.query(User).filter_by(email="kabir@example.com").one().profile.customer_type == "cs_student"


def test_cannot_continue_someone_elses_session(client):
    use_llm(ScriptedLLM({"primary_use": "gaming"}, {"primary_use": "gaming"}))
    owner = client.post("/api/v1/assistant/intent", headers=login(client), json={"message": "gaming laptop"}).json()
    other = login(client, email="other@example.com")
    response = client.post(
        "/api/v1/assistant/intent", headers=other, json={"message": "gaming laptop", "session_id": owner["session_id"]}
    )
    assert response.status_code == 404


def test_ai_failure_returns_safe_error(client):
    use_llm(ScriptedLLM(LLMTimeoutError("slow")))
    response = client.post("/api/v1/assistant/intent", headers=login(client), json={"message": "laptop please"})
    assert response.status_code == 502
    assert response.json()["error"]["code"] == "ai_unavailable"


def test_missing_key_returns_503(client, monkeypatch):
    from app.core.config import get_settings

    monkeypatch.setattr(get_settings(), "gemini_api_key", "")
    get_llm_client.cache_clear()
    response = client.post("/api/v1/assistant/intent", headers=login(client), json={"message": "laptop please"})
    assert response.status_code == 503
