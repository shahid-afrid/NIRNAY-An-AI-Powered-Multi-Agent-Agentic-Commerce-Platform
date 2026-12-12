from decimal import Decimal

from app.llm.errors import LLMTimeoutError
from app.models import Product, ProductVariant
from tests.fakes.llm import ScriptedLLM


def sign_in(client):
    client.post("/api/v1/auth/register", json={"email": "j@example.com", "full_name": "Jaya", "password": "journey9x"})
    token = client.post("/api/v1/auth/login", json={"email": "j@example.com", "password": "journey9x"}).json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def use_llm(llm):
    from app.llm.client import get_optional_llm_client
    from app.main import app

    app.dependency_overrides[get_optional_llm_client] = lambda: llm


def add_laptops(db):
    product = Product(brand="Lenovo", family="IdeaPad Slim 5", model="14IMH9")
    db.add_all([
        ProductVariant(product=product, sku="LEN-16", variant_name="Core Ultra 5 / 16GB / 512GB", ram_gb=16,
                       storage_gb=512, gpu="Intel Arc Graphics", listed_price=Decimal("65000")),
        ProductVariant(product=product, sku="LEN-32", variant_name="Core Ultra 7 / 32GB / 1TB", ram_gb=32,
                       storage_gb=1024, gpu="Intel Arc Graphics", listed_price=Decimal("95000")),
    ])
    db.commit()


def test_one_message_runs_intent_then_research(client, db):
    add_laptops(db)
    headers = sign_in(client)
    use_llm(ScriptedLLM({"primary_use": "programming", "budget_max_inr": 70000}, LLMTimeoutError("slow")))
    body = client.post("/api/v1/assistant/journey", headers=headers,
                       json={"message": "Coding laptop under 70k"}).json()
    assert [(s["agent"], s["status"]) for s in body["steps"]] == [("intent", "completed"), ("research", "completed")]
    assert body["requirements_complete"] is True and body["awaiting"] is None and body["error"] is None
    skus = [c["variant"]["sku"] for c in body["research"]["research"]["candidates"]]
    assert "LEN-16" in skus
    assert body["research"]["summary_status"] == "unavailable"


def test_incomplete_request_stops_and_asks(client, db):
    headers = sign_in(client)
    use_llm(ScriptedLLM({"primary_use": "programming"}))
    body = client.post("/api/v1/assistant/journey", headers=headers, json={"message": "I code a lot"}).json()
    assert [s["agent"] for s in body["steps"]] == ["intent"]
    assert body["awaiting"] == "requirements" and body["research"] is None
    assert any("spend" in q.lower() for q in body["follow_up_questions"])

    use_llm(ScriptedLLM({"budget_max_inr": 70000}, LLMTimeoutError("slow")))
    body = client.post("/api/v1/assistant/journey", headers=headers,
                       json={"message": "70000 rupees", "session_id": body["session_id"]}).json()
    assert body["requirements"]["primary_use"] == "programming" and body["requirements_complete"]
    assert [s["agent"] for s in body["steps"]] == ["intent", "research"]


def test_nothing_fits_is_said_honestly(client, db):
    headers = sign_in(client)
    use_llm(ScriptedLLM({"primary_use": "gaming", "budget_max_inr": 30000}))
    body = client.post("/api/v1/assistant/journey", headers=headers, json={"message": "gaming laptop, 30k"}).json()
    assert body["awaiting"] == "change_requirements"
    assert body["research"]["research"]["candidates"] == []


def test_without_gemini_a_free_text_request_explains_the_alternative(client, db):
    headers = sign_in(client)
    use_llm(None)
    body = client.post("/api/v1/assistant/journey", headers=headers, json={"message": "Coding laptop 70k"}).json()
    assert body["error"]["code"] == "ai_unavailable"
    assert "form" in body["error"]["message"]


def test_request_needs_a_message_or_session(client, db):
    headers = sign_in(client)
    assert client.post("/api/v1/assistant/journey", headers=headers, json={}).status_code == 422
    assert client.post("/api/v1/assistant/journey", json={"message": "hello there"}).status_code == 401
