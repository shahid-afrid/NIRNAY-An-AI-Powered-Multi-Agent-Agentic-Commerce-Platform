from decimal import Decimal

from app.agents.research_agent import ResearchAgent
from app.agents.schemas import IntentExtraction
from app.llm.client import get_llm_client, get_optional_llm_client
from app.llm.errors import LLMInvalidOutputError
from app.main import app
from app.models import Product, ProductVariant
from app.services.research_service import ResearchService
from tests.fakes.llm import ScriptedLLM

REQ = IntentExtraction(budget_max_inr=80000, primary_use="gaming", needs_dedicated_gpu=True)


def seed(db):
    product = Product(brand="HP", family="Victus 15", model="15-fa1317TX")
    db.add(ProductVariant(product=product, sku="HP-1", variant_name="i5 / 16GB / RTX 4050", ram_gb=16,
                          gpu="NVIDIA GeForce RTX 4050 Laptop GPU", listed_price=Decimal("79490")))
    db.commit()


def test_candidates_come_from_research_even_with_summary(db):
    seed(db)
    llm = ScriptedLLM({"summary": "One laptop fits: the HP Victus at 79490 rupees with 16 GB RAM.", "gaps": []})
    result = ResearchAgent(ResearchService(db), llm).run(REQ)
    assert [c.variant.sku for c in result.research.candidates] == ["HP-1"]
    assert result.summary_status == "generated"


def test_summary_with_invented_numbers_is_rejected(db):
    seed(db)
    llm = ScriptedLLM({"summary": "The HP Victus runs games at 120 fps and lasts 9 hours.", "gaps": []})
    result = ResearchAgent(ResearchService(db), llm).run(REQ)
    assert result.summary is None and result.summary_status == "rejected"
    assert result.research.candidates  # research still returned


def test_ai_failure_keeps_research(db):
    seed(db)
    result = ResearchAgent(ResearchService(db), ScriptedLLM(LLMInvalidOutputError("bad"))).run(REQ)
    assert result.summary_status == "unavailable"
    assert len(result.research.candidates) == 1


def test_works_without_gemini(db):
    seed(db)
    result = ResearchAgent(ResearchService(db), None).run(REQ)
    assert result.summary_status == "unavailable" and len(result.research.candidates) == 1


def test_research_endpoint_requires_complete_requirements(client, db):
    seed(db)
    client.post("/api/v1/auth/register", json={"email": "n@example.com", "full_name": "Nisha", "password": "games2026"})
    token = client.post("/api/v1/auth/login", json={"email": "n@example.com", "password": "games2026"}).json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    app.dependency_overrides[get_llm_client] = lambda: ScriptedLLM({"primary_use": "gaming"})
    app.dependency_overrides[get_optional_llm_client] = lambda: None
    session = client.post("/api/v1/assistant/intent", headers=headers, json={"message": "gaming laptop"}).json()
    blocked = client.post(f"/api/v1/assistant/sessions/{session['session_id']}/research", headers=headers)
    assert blocked.status_code == 400
    assert blocked.json()["error"]["code"] == "requirements_incomplete"

    client.put(
        f"/api/v1/assistant/sessions/{session['session_id']}/requirements", headers=headers,
        json={"requirements": {**session["requirements"], "budget_max_inr": 80000, "needs_dedicated_gpu": True}},
    )
    body = client.post(f"/api/v1/assistant/sessions/{session['session_id']}/research", headers=headers).json()
    assert [c["variant"]["sku"] for c in body["research"]["candidates"]] == ["HP-1"]
    assert body["summary"] is None and body["summary_status"] == "unavailable"
