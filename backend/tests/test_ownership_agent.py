from datetime import UTC, date, datetime

from app.agents.ownership_agent import OwnershipAgent, add_months, coverage
from app.llm.client import get_optional_llm_client
from app.llm.errors import LLMError
from app.main import app
from app.models import Order, ProductEvidence
from app.schemas.ownership import OwnershipRead
from tests.fakes.llm import ScriptedLLM
from tests.test_checkout_approval import ready
from tests.test_sandbox_checkout import approve, place

START = date(2026, 12, 11)
SEEN = datetime(2026, 12, 1, tzinfo=UTC)


def evidence(claim, value, status="verified", source="Lenovo India product page"):
    return ProductEvidence(claim=claim, claim_value=value, source_name=source, source_url=None,
                           retrieved_at=SEEN, status=status)


def test_months_are_added_by_the_calendar():
    assert add_months(START, 12) == date(2027, 12, 11)
    assert add_months(date(2026, 1, 31), 1) == date(2026, 2, 28)
    assert add_months(date(2027, 11, 30), 3) == date(2028, 2, 29)


def test_no_source_means_unknown_and_no_date():
    result = coverage("warranty", [], START, START)
    assert result.status == "unknown" and result.ends_on is None and result.length is None
    assert "No source we hold states the warranty" in result.note


def test_a_verified_warranty_runs_from_the_order_date():
    result = coverage("warranty", [evidence("warranty_months", "12")], START, date(2027, 1, 11))
    assert result.status == "active" and result.length == "12 months"
    assert result.ends_on == date(2027, 12, 11) and result.days_left == 334
    assert "runs until 11 Dec 2027" in result.note and result.sources[0].name == "Lenovo India product page"


def test_disagreeing_sources_are_shown_without_a_date():
    result = coverage("warranty", [evidence("warranty_months", "12"), evidence("warranty_months", "24", source="Shop listing")],
                      START, START)
    assert result.status == "conflicting" and result.ends_on is None
    assert "12 months" in result.note and "24 months (Shop listing)" in result.note


def test_unverified_sources_are_flagged_and_ended_periods_say_so():
    unverified = coverage("returns", [evidence("return_window_days", "7", status="unverified")], START, START)
    assert unverified.status == "unconfirmed" and unverified.ends_on == date(2026, 12, 18)
    assert "not verified" in unverified.note

    ended = coverage("returns", [evidence("return_window_days", "7")], START, date(2027, 1, 1))
    assert ended.status == "ended" and ended.days_left < 0 and "ended on 18 Dec 2026" in ended.note

    unreadable = coverage("warranty", [evidence("warranty_months", "one year")], START, START)
    assert unreadable.status == "unknown" and unreadable.ends_on is None


def sandbox_order(client, db, **evidence_rows):
    variant, headers = ready(client, db)
    for claim, value in evidence_rows.items():
        row = evidence(claim, value)
        row.variant_id = variant.id
        db.add(row)
    db.commit()
    order = place(client, headers, approve(client, headers)).json()
    return order, headers


def test_the_ownership_record_uses_sources_and_labels_the_sandbox(client, db):
    order, headers = sandbox_order(client, db, warranty_months="12")
    response = client.get(f"/api/v1/ownership/orders/{order['id']}", headers=headers)
    assert response.status_code == 200
    record = response.json()
    warranty, returns = record["items"][0]["coverage"]
    assert warranty["status"] == "active" and warranty["length"] == "12 months"
    assert returns["status"] == "unknown" and returns["ends_on"] is None
    assert [event["title"] for event in record["timeline"]] == ["Order created", "Paid in the sandbox"]
    assert "no money moved" in record["sandbox_note"]


def test_someone_elses_order_is_not_found(client, db):
    order, _ = sandbox_order(client, db)
    client.post("/api/v1/auth/register", json={"email": "p@example.com", "full_name": "Priya", "password": "another9x"})
    token = client.post("/api/v1/auth/login", json={"email": "p@example.com", "password": "another9x"}).json()["access_token"]
    response = client.get(f"/api/v1/ownership/orders/{order['id']}", headers={"Authorization": f"Bearer {token}"})
    assert response.status_code == 404


def test_questions_are_answered_from_the_record_without_gemini(client, db):
    order, headers = sandbox_order(client, db, warranty_months="12")
    app.dependency_overrides[get_optional_llm_client] = lambda: None
    answer = client.post(f"/api/v1/ownership/orders/{order['id']}/questions", headers=headers,
                         json={"question": "When does my warranty end?"}).json()
    assert answer["answer_source"] == "template"
    assert "12 months" in answer["answer"] and "Sandbox order: no shop received it" in answer["answer"]

    returns = client.post(f"/api/v1/ownership/orders/{order['id']}/questions", headers=headers,
                          json={"question": "Can I return it?"}).json()
    assert "No source we hold states the return window" in returns["answer"]


def test_generated_answers_are_checked_before_they_are_shown(client, db):
    order, headers = sandbox_order(client, db, warranty_months="12")

    def ask(*answers):
        app.dependency_overrides[get_optional_llm_client] = lambda: ScriptedLLM(*answers)
        return client.post(f"/api/v1/ownership/orders/{order['id']}/questions", headers=headers,
                           json={"question": "How long is the warranty?"}).json()

    good = ask({"answer": "The warranty is 12 months from the order date.", "answered_from_facts": True})
    assert good["answer_source"] == "gemini" and good["warnings"] == []

    invented = ask({"answer": "You have 36 months of cover.", "answered_from_facts": True})
    assert invented["answer_source"] == "template" and "figures not in the order record" in invented["warnings"][0]

    real_world = ask({"answer": "Your laptop was delivered and has 12 months of warranty.", "answered_from_facts": True})
    assert real_world["answer_source"] == "template" and "described the sandbox order as real" in real_world["warnings"][0]

    unavailable = ask(LLMError("quota"))
    assert unavailable["answer_source"] == "template" and "unavailable" in unavailable["warnings"][0]


def test_a_declined_order_has_no_cover(client, db):
    _, headers = ready(client, db)
    failed = place(client, headers, approve(client, headers), outcome="decline").json()
    record = client.get(f"/api/v1/ownership/orders/{failed['id']}", headers=headers).json()
    assert record["items"][0]["coverage"] == [] and record["timeline"][-1]["title"] == "Payment declined"
    answer = OwnershipAgent().answer(OwnershipRead.model_validate(record), "Is it under warranty?", START)
    assert "did not go through, so nothing was ordered" in answer.answer
    assert db.query(Order).one().status == "failed"
