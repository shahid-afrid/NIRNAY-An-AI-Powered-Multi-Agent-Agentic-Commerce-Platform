import uuid
from decimal import Decimal

from app.agents.decision_agent import DecisionAgent
from app.agents.schemas import IntentExtraction
from app.decision.comparison import compare
from app.decision.scoring import score_comparison
from app.decision.verdict import decide
from app.llm.errors import LLMTimeoutError
from app.schemas.product import VariantWithProduct
from tests.fakes.llm import ScriptedLLM

KEYS = ("processor", "ram_gb", "storage_gb", "gpu", "display_size_in", "battery_wh", "weight_kg", "listed_price")
VERIFIED = {k: "verified" for k in KEYS}
FULL = dict(processor="Core i5", ram_gb=16, storage_gb=512, gpu="Intel Arc Graphics", display_size_in=Decimal("14"),
            battery_wh=Decimal("57"), weight_kg=Decimal("1.48"), listed_price=Decimal("65000"), cpu_cores=8,
            availability="in_stock")
STUDENT = IntentExtraction(primary_use="programming", budget_max_inr=70000, portability_importance="high")


def variant(sku, **specs):
    return VariantWithProduct(id=uuid.uuid4(), product_id=uuid.uuid4(), currency="INR", sku=sku, variant_name=sku,
                              brand="B", family="F", model=sku, **specs)


def run(req, variants, statuses=None, selected=None):
    statuses = statuses if statuses is not None else {str(v.id): VERIFIED for v in variants}
    scored = score_comparison(req, variants, compare(req, variants), statuses)
    return decide(variants, scored, statuses, selected), scored, statuses


def test_buy_when_everything_is_known_and_fits():
    verdict, _, _ = run(STUDENT, [variant("thin", **FULL)])
    assert verdict.verdict == "BUY" and verdict.confidence == "high"
    assert verdict.reasons[0].rule == "meets_needs"


def test_wait_when_price_is_outdated():
    v = variant("thin", **FULL)
    verdict, _, _ = run(STUDENT, [v], {str(v.id): {**VERIFIED, "listed_price": "outdated"}})
    assert verdict.verdict == "WAIT"
    assert [r.rule for r in verdict.reasons] == ["price_not_current"]


def test_wait_when_a_requirement_is_unconfirmed():
    verdict, _, _ = run(STUDENT, [variant("thin", **{**FULL, "weight_kg": None})])
    assert verdict.verdict == "WAIT"
    assert any(r.rule == "requirement_unconfirmed" and "Easy to carry" in r.detail for r in verdict.reasons)


def test_avoid_when_a_hard_requirement_is_missed_and_nothing_better():
    req = IntentExtraction(primary_use="gaming", budget_max_inr=70000)
    verdict, _, _ = run(req, [variant("thin", **FULL)])
    assert verdict.verdict == "AVOID"
    assert any(r.rule == "hard_requirement_missed" for r in verdict.reasons)


def test_alternative_when_the_chosen_laptop_is_clearly_worse():
    good = variant("good", **FULL)
    heavy = variant("heavy", **{**FULL, "weight_kg": Decimal("2.4"), "battery_wh": Decimal("41"), "ram_gb": 8})
    verdict, _, _ = run(STUDENT, [good, heavy], selected=str(heavy.id))
    assert verdict.verdict == "ALTERNATIVE"
    assert verdict.selected_sku == "heavy" and verdict.alternative_sku == "good"


def test_explanation_uses_template_without_gemini():
    v = variant("thin", **FULL)
    _, scored, statuses = run(STUDENT, [v])
    result = DecisionAgent(None).run(STUDENT, [v], scored, statuses)
    assert result.explanation_source == "template"
    assert result.verdict.verdict == "BUY" and "fits what you asked for" in result.explanation.headline


def test_gemini_explains_but_cannot_change_the_verdict():
    v = variant("thin", **FULL)
    _, scored, statuses = run(STUDENT, [v])
    llm = ScriptedLLM({"headline": "A sound choice for coding", "why": "It meets every need you listed."},
                      {"headline": "Avoid this laptop", "why": "It meets every need you listed."})
    result = DecisionAgent(llm).run(STUDENT, [v], scored, statuses)
    assert result.explanation_source == "gemini" and result.verdict.verdict == "BUY"
    assert '"verdict": "BUY"' in llm.prompts[0]

    contradicting = DecisionAgent(llm).run(STUDENT, [v], scored, statuses)
    assert contradicting.verdict.verdict == "BUY" and contradicting.explanation_source == "template"


def test_invented_numbers_are_rejected():
    v = variant("thin", **FULL)
    _, scored, statuses = run(STUDENT, [v])
    llm = ScriptedLLM({"headline": "Good pick", "why": "Battery lasts 14 hours and it costs 58000."})
    result = DecisionAgent(llm).run(STUDENT, [v], scored, statuses)
    assert result.explanation_source == "template" and result.warnings


def test_llm_failure_falls_back_to_template():
    v = variant("thin", **FULL)
    _, scored, statuses = run(STUDENT, [v])
    result = DecisionAgent(ScriptedLLM(LLMTimeoutError("slow"))).run(STUDENT, [v], scored, statuses)
    assert result.explanation_source == "template" and result.warnings


def test_decide_endpoint(client, db):
    from app.llm.client import get_llm_client, get_optional_llm_client
    from app.main import app
    from app.models import Product, ProductVariant, ShoppingSession

    product = Product(brand="Lenovo", family="IdeaPad", model="Slim 5")
    a = ProductVariant(product=product, sku="SKU-A", variant_name="variant a", ram_gb=16, listed_price=Decimal("60000"))
    b = ProductVariant(product=product, sku="SKU-B", variant_name="variant b", ram_gb=8, listed_price=Decimal("50000"))
    db.add_all([a, b])
    db.commit()
    client.post("/api/v1/auth/register", json={"email": "d@example.com", "full_name": "Dev", "password": "decide9x"})
    token = client.post("/api/v1/auth/login", json={"email": "d@example.com", "password": "decide9x"}).json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}
    app.dependency_overrides[get_llm_client] = lambda: ScriptedLLM({"primary_use": "programming", "budget_max_inr": 70000})
    app.dependency_overrides[get_optional_llm_client] = lambda: None
    session = client.post("/api/v1/assistant/intent", headers=headers, json={"message": "coding laptop, 70k"}).json()

    url = f"/api/v1/assistant/sessions/{session['session_id']}/decide"
    body = client.post(url, headers=headers, json={"variant_ids": [str(a.id), str(b.id)]}).json()
    assert body["verdict"]["verdict"] == "WAIT"  # no sources for the price or specs yet
    assert body["verdict"]["selected_sku"] == "SKU-A"
    assert body["explanation_source"] == "template"
    assert db.get(ShoppingSession, uuid.UUID(session["session_id"])).status == "decided"

    outside = {"variant_ids": [str(a.id)], "selected_variant_id": str(b.id)}
    assert client.post(url, headers=headers, json=outside).status_code == 422
