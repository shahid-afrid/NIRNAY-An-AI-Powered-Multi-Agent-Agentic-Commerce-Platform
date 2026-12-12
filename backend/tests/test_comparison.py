import uuid
from decimal import Decimal

from app.agents.schemas import IntentExtraction
from app.decision.comparison import compare
from app.decision.rules import derive_targets
from app.schemas.product import VariantWithProduct


def variant(sku, **specs):
    base = dict(id=uuid.uuid4(), product_id=uuid.uuid4(), currency="INR", sku=sku, variant_name=sku,
                brand="B", family="F", model=sku)
    return VariantWithProduct(**base, **specs)


GAMER = variant("gamer", listed_price=Decimal("79490"), ram_gb=16, storage_gb=1024,
                gpu="NVIDIA GeForce RTX 4050 Laptop GPU", refresh_rate_hz=144)
THIN = variant("thin", listed_price=Decimal("65000"), ram_gb=16, storage_gb=512, gpu="Intel Arc Graphics",
               weight_kg=Decimal("1.48"), ram_upgradeable=False, refresh_rate_hz=60)
MYSTERY = variant("mystery", ram_gb=None, gpu=None)


def statuses(result, sku):
    row = next(r for r in result.candidates if r.sku == sku)
    return {c.key: c.status for c in row.checks}, row


def test_targets_depend_on_the_customer():
    student = {t.key: t.target for t in derive_targets(IntentExtraction(primary_use="office"))}
    gamer = {t.key: t.target for t in derive_targets(IntentExtraction(primary_use="gaming"))}
    assert student["ram"] == "≥ 8 GB" and "dedicated_gpu" not in student
    assert gamer["ram"] == "≥ 16 GB" and gamer["dedicated_gpu"] == "Required" and gamer["refresh_rate"] == "≥ 120 Hz"


def test_gaming_laptop_is_not_automatically_better_for_a_student():
    req = IntentExtraction(primary_use="programming", budget_max_inr=70000, portability_importance="high")
    result = compare(req, [GAMER, THIN])
    gamer, _ = statuses(result, "gamer")
    thin, _ = statuses(result, "thin")
    assert gamer["budget"] == "not_met" and gamer["weight"] == "unknown"
    assert thin["budget"] == "met" and thin["weight"] == "met"


def test_unknown_data_is_never_met():
    req = IntentExtraction(primary_use="gaming", budget_max_inr=80000)
    checks, row = statuses(compare(req, [MYSTERY, GAMER]), "mystery")
    assert set(checks.values()) == {"unknown"}
    assert row.met == 0 and row.unknown == len(checks)
    assert any(d.startswith("Memory: not known yet") for d in row.disadvantages)


def test_stretch_budget_is_partly_met():
    checks, _ = statuses(compare(IntentExtraction(budget_max_inr=75000), [GAMER]), "gamer")
    assert checks["budget"] == "partly"


def test_relative_advantages_use_only_known_values():
    result = compare(IntentExtraction(primary_use="gaming"), [GAMER, THIN, MYSTERY])
    _, gamer = statuses(result, "gamer")
    _, thin = statuses(result, "thin")
    _, mystery = statuses(result, "mystery")
    assert any("Dedicated graphics" in a for a in gamer.advantages)
    assert any("Best price" in a for a in thin.advantages)
    assert any("cannot be upgraded" in d for d in thin.disadvantages)
    assert not mystery.advantages


def test_compare_endpoint_saves_and_checks_input(client, db):
    from app.llm.client import get_llm_client
    from app.main import app
    from app.models import Product, ProductComparison, ProductVariant
    from tests.fakes.llm import ScriptedLLM

    product = Product(brand="HP", family="Victus", model="15")
    a = ProductVariant(product=product, sku="SKU-A", variant_name="variant a", ram_gb=16, listed_price=Decimal("60000"))
    b = ProductVariant(product=product, sku="SKU-B", variant_name="variant b", ram_gb=8, listed_price=Decimal("50000"))
    db.add_all([a, b])
    db.commit()
    client.post("/api/v1/auth/register", json={"email": "c@example.com", "full_name": "Chitra", "password": "compare9x"})
    token = client.post("/api/v1/auth/login", json={"email": "c@example.com", "password": "compare9x"}).json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}
    app.dependency_overrides[get_llm_client] = lambda: ScriptedLLM({"primary_use": "programming", "budget_max_inr": 70000})
    session = client.post("/api/v1/assistant/intent", headers=headers, json={"message": "coding laptop, 70k"}).json()

    url = f"/api/v1/assistant/sessions/{session['session_id']}/compare"
    body = client.post(url, headers=headers, json={"variant_ids": [str(a.id), str(b.id)]}).json()
    ram = {r["sku"]: next(c["status"] for c in r["checks"] if c["key"] == "ram") for r in body["candidates"]}
    assert ram == {"SKU-A": "met", "SKU-B": "not_met"}
    assert [s["sku"] for s in body["scores"]] == ["SKU-A", "SKU-B"]
    assert "Source for price" in body["scores"][0]["missing_evidence"]
    stored = db.query(ProductComparison).one()
    assert stored.result["scores"][0]["sku"] == "SKU-A"

    assert client.post(url, headers=headers, json={"variant_ids": [str(a.id)]}).status_code == 422
    assert client.post(url, headers=headers, json={"variant_ids": [str(a.id), str(a.id)]}).status_code == 400
    assert client.post(url, headers=headers, json={"variant_ids": [str(a.id), str(uuid.uuid4())]}).status_code == 404
