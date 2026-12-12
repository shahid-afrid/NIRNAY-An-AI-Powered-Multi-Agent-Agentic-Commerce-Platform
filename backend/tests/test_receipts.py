import uuid
from datetime import UTC, datetime
from decimal import Decimal

from app.models import DecisionReceipt, Product, ProductEvidence, ProductVariant
from tests.fakes.llm import ScriptedLLM


def sign_in(client, email):
    client.post("/api/v1/auth/register", json={"email": email, "full_name": "Asha", "password": "receipt9x"})
    token = client.post("/api/v1/auth/login", json={"email": email, "password": "receipt9x"}).json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def setup_decision(client, db):
    from app.llm.client import get_llm_client, get_optional_llm_client
    from app.main import app

    product = Product(brand="Lenovo", family="IdeaPad Slim 5", model="14IMH9")
    a = ProductVariant(product=product, sku="SKU-A", variant_name="Core Ultra 5 / 16GB / 512GB", ram_gb=16,
                       storage_gb=512, listed_price=Decimal("60000"), availability="in_stock")
    b = ProductVariant(product=product, sku="SKU-B", variant_name="Core Ultra 5 / 8GB / 512GB", ram_gb=8,
                       storage_gb=512, listed_price=Decimal("50000"))
    db.add_all([a, b])
    db.flush()
    db.add_all([
        ProductEvidence(variant_id=a.id, claim="ram_gb", claim_value="16", source_name="Lenovo PSREF",
                        source_url="https://psref.lenovo.com/", retrieved_at=datetime.now(UTC), status="verified"),
        ProductEvidence(variant_id=a.id, claim="storage_gb", claim_value="512", source_name="Lenovo PSREF",
                        retrieved_at=datetime.now(UTC), status="verified"),
        ProductEvidence(variant_id=a.id, claim="storage_gb", claim_value="1024", source_name="Shop listing",
                        retrieved_at=datetime.now(UTC), status="unverified"),
    ])
    db.commit()
    headers = sign_in(client, "asha@example.com")
    app.dependency_overrides[get_llm_client] = lambda: ScriptedLLM({"primary_use": "programming", "budget_max_inr": 70000})
    app.dependency_overrides[get_optional_llm_client] = lambda: None
    session = client.post("/api/v1/assistant/intent", headers=headers, json={"message": "coding laptop, 70k"}).json()
    url = f"/api/v1/assistant/sessions/{session['session_id']}/decide"
    body = client.post(url, headers=headers, json={"variant_ids": [str(a.id), str(b.id)]}).json()
    return headers, body, a


def test_decision_saves_a_complete_receipt(client, db):
    headers, body, a = setup_decision(client, db)
    stored = db.get(DecisionReceipt, uuid.UUID(body["receipt_id"]))
    assert stored.verdict == body["verdict"]["verdict"] and stored.variant_id == a.id

    receipt = client.get(f"/api/v1/receipts/{body['receipt_id']}", headers=headers).json()
    content = receipt["content"]
    assert content["product"]["sku"] == "SKU-A"
    assert content["requirements"]["budget_max_inr"] == 70000
    specs = {line["key"]: line for line in content["specifications"]}
    assert specs["ram_gb"]["value"] == "16 GB" and specs["ram_gb"]["label"] == "Memory"
    assert [line["key"] for line in content["specifications"]][:3] == ["processor", "cpu_cores", "ram_gb"]
    assert content["price"]["price_evidence"] == "no source"
    assert [alt["sku"] for alt in content["alternatives"]] == ["SKU-B"]
    sources = {(s["claim"], s["value"]) for s in content["evidence_sources"]}
    assert ("ram_gb", "16") in sources and ("storage_gb", "1024") in sources
    assert "Sources disagree on: storage" in content["risks"]
    assert "Source for processor" in content["missing_information"]
    assert content["rules_version"] == "decision-rules-1"
    assert receipt["changes_since"] == []


def test_receipts_are_listed_and_private(client, db):
    headers, body, _ = setup_decision(client, db)
    listed = client.get("/api/v1/receipts", headers=headers).json()
    assert [r["id"] for r in listed] == [body["receipt_id"]]
    assert listed[0]["product_name"].startswith("Lenovo IdeaPad Slim 5")

    other = sign_in(client, "ravi@example.com")
    assert client.get("/api/v1/receipts", headers=other).json() == []
    assert client.get(f"/api/v1/receipts/{body['receipt_id']}", headers=other).status_code == 404
    assert client.get(f"/api/v1/receipts/{body['receipt_id']}").status_code == 401


def test_revisiting_shows_what_changed(client, db):
    headers, body, a = setup_decision(client, db)
    a.listed_price = Decimal("64990")
    a.availability = "out_of_stock"
    db.commit()
    receipt = client.get(f"/api/v1/receipts/{body['receipt_id']}", headers=headers).json()
    assert receipt["changes_since"] == ["Price changed from ₹60,000 to ₹64,990.", "Now out of stock."]
    assert Decimal(receipt["content"]["price"]["listed_price"]) == Decimal("60000")
