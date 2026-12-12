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


SLOW = LLMTimeoutError("slow")


def test_one_message_runs_intent_research_and_decision(client, db):
    add_laptops(db)
    headers = sign_in(client)
    use_llm(ScriptedLLM({"primary_use": "programming", "budget_max_inr": 70000}, SLOW, SLOW))
    body = client.post("/api/v1/assistant/journey", headers=headers,
                       json={"message": "Coding laptop under 70k"}).json()
    assert [(s["agent"], s["status"]) for s in body["steps"]] == [
        ("intent", "completed"), ("research", "completed"), ("decision", "completed")]
    assert body["requirements_complete"] is True and body["awaiting"] is None and body["error"] is None
    skus = [c["variant"]["sku"] for c in body["research"]["research"]["candidates"]]
    assert skus[0] == "LEN-16"
    assert body["research"]["summary_status"] == "unavailable"
    verdict = body["decision"]["verdict"]
    assert verdict["selected_sku"] == "LEN-16" and verdict["verdict"] == "WAIT"  # no sources on record yet
    assert body["next_actions"] == ["check_again_later", "compare_more"]
    assert body["receipt_id"] == body["decision"]["receipt_id"]
    assert body["steps"][2]["detail"].startswith("WAIT for LEN-16")


def test_customer_choice_is_respected(client, db):
    add_laptops(db)
    headers = sign_in(client)
    use_llm(ScriptedLLM({"primary_use": "programming", "budget_max_inr": 70000}, SLOW))
    first = client.post("/api/v1/assistant/journey", headers=headers, json={"message": "Coding laptop under 70k"})
    session_id = first.json()["session_id"]
    ids = {c["variant"]["sku"]: c["variant"]["id"] for c in first.json()["research"]["research"]["candidates"]}

    use_llm(ScriptedLLM(SLOW, SLOW))
    expensive = db.query(ProductVariant).filter_by(sku="LEN-32").one()
    body = client.post("/api/v1/assistant/journey", headers=headers, json={
        "session_id": session_id, "variant_ids": [ids["LEN-16"], str(expensive.id)],
        "selected_variant_id": str(expensive.id)}).json()
    assert [s["agent"] for s in body["steps"]] == ["intent", "research", "decision"]
    verdict = body["decision"]["verdict"]
    assert verdict["selected_sku"] == "LEN-32"
    # 95,000 is far over a 70,000 budget, and the other laptop compared avoids that.
    assert verdict["verdict"] == "ALTERNATIVE" and verdict["alternative_sku"] == "LEN-16"
    assert body["next_actions"] == ["decide_on_alternative", "keep_my_choice"]


def test_incomplete_request_stops_and_asks(client, db):
    headers = sign_in(client)
    use_llm(ScriptedLLM({"primary_use": "programming"}))
    body = client.post("/api/v1/assistant/journey", headers=headers, json={"message": "I code a lot"}).json()
    assert [s["agent"] for s in body["steps"]] == ["intent"]
    assert body["awaiting"] == "requirements" and body["research"] is None
    assert any("spend" in q.lower() for q in body["follow_up_questions"])

    use_llm(ScriptedLLM({"budget_max_inr": 70000}, SLOW))
    body = client.post("/api/v1/assistant/journey", headers=headers,
                       json={"message": "70000 rupees", "session_id": body["session_id"]}).json()
    assert body["requirements"]["primary_use"] == "programming" and body["requirements_complete"]
    assert [s["agent"] for s in body["steps"]] == ["intent", "research"]
    assert body["awaiting"] == "change_requirements"  # no laptops in this test's catalogue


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
