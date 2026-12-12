from app.models import CustomerRequirement, ShoppingSession
from tests.test_shopping_workflow import laptop, sign_in


def test_a_session_can_start_from_the_form_without_ai(client, db):
    laptop(db)
    headers = sign_in(client)
    response = client.post("/api/v1/assistant/sessions", headers=headers,
                           json={"requirements": {"budget_max_inr": 70000, "primary_use": "programming"}})
    assert response.status_code == 201
    body = response.json()
    assert body["is_complete"] is True and body["source"] == "customer_form"
    record = db.query(CustomerRequirement).one()
    assert record.source == "customer_form" and record.raw_message is None and record.prompt_version is None

    research = client.post(f"/api/v1/assistant/sessions/{body['session_id']}/research", headers=headers)
    assert research.status_code == 200 and research.json()["research"]["candidates"]


def test_an_incomplete_form_asks_for_what_is_missing(client, db):
    headers = sign_in(client)
    body = client.post("/api/v1/assistant/sessions", headers=headers,
                       json={"requirements": {"primary_use": "programming"}}).json()
    assert body["is_complete"] is False and body["missing_essentials"] == ["budget_max_inr"]
    assert body["follow_up_questions"] and "spend" in body["follow_up_questions"][0]
    assert db.query(ShoppingSession).one().status == "collecting"


def test_form_values_are_validated(client, db):
    headers = sign_in(client)
    response = client.post("/api/v1/assistant/sessions", headers=headers,
                           json={"requirements": {"budget_max_inr": 500, "primary_use": "programming"}})
    assert response.status_code == 422
