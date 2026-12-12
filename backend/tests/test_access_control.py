"""Access control across the whole API: every customer route needs a token, catalogue changes need
the administrator key, and nobody can read or change another customer's sessions, receipts, cart,
approvals or orders. Routes come from the OpenAPI schema, so a new route is covered automatically."""

import re
import uuid

import pytest

from app.main import app
from tests.test_checkout_approval import ready
from tests.test_sandbox_checkout import approve, place

PUBLIC = {
    ("get", "/api/v1/health"),
    ("get", "/api/v1/health/db"),
    ("get", "/api/v1/health/ai"),
    ("post", "/api/v1/auth/register"),
    ("post", "/api/v1/auth/login"),
    ("get", "/api/v1/catalogue/variants"),
    ("get", "/api/v1/catalogue/variants/{variant_id}"),
    ("get", "/api/v1/catalogue/products/{product_id}"),
    ("get", "/api/v1/catalogue/variants/{variant_id}/evidence"),
}


def operations():
    for path, ops in app.openapi()["paths"].items():
        for method in ops:
            yield method, path


ADMIN = sorted((m, p) for m, p in operations() if p.startswith("/api/v1/catalogue") and m != "get")
PROTECTED = sorted((m, p) for m, p in operations() if (m, p) not in PUBLIC and (m, p) not in ADMIN)


def concrete(path: str) -> str:
    return re.sub(r"\{[^}]+\}", str(uuid.uuid4()), path)


def assert_error(response, status, code=None):
    assert response.status_code == status
    error = response.json()["error"]
    assert error["message"] and (code is None or error["code"] == code)


def test_the_route_lists_are_not_empty():
    assert len(PROTECTED) >= 25 and len(ADMIN) >= 3


@pytest.mark.parametrize(("method", "path"), PROTECTED)
def test_every_customer_route_needs_a_token(client, method, path):
    assert_error(client.request(method, concrete(path), json={}), 401)


@pytest.mark.parametrize(("method", "path"), ADMIN)
def test_catalogue_changes_need_the_admin_key(client, method, path):
    assert_error(client.request(method, concrete(path), json={}), 403, "admin_key_required")
    wrong = client.request(method, concrete(path), json={}, headers={"X-Admin-Key": "guess"})
    assert_error(wrong, 403, "admin_key_required")


def test_bad_tokens_are_refused(client):
    for header in ("Bearer not-a-token", "Bearer eyJhbGciOiJIUzI1NiJ9.e30.c2lnbmF0dXJl", "Basic abc"):
        assert_error(client.get("/api/v1/auth/me", headers={"Authorization": header}), 401)


def test_a_customer_cannot_reach_another_customers_things(client, db):
    _, owner = ready(client, db)
    item_id = client.get("/api/v1/cart", headers=owner).json()["items"][0]["item_id"]
    session = client.post("/api/v1/assistant/sessions", headers=owner,
                          json={"requirements": {"budget_max_inr": 90000, "primary_use": "programming"}}).json()
    session_id = session["session_id"]
    approval_id = approve(client, owner)
    order_id = place(client, owner, approval_id).json()["id"]

    client.post("/api/v1/auth/register", json={"email": "other@example.com", "full_name": "Other", "password": "another9x"})
    token = client.post("/api/v1/auth/login", json={"email": "other@example.com", "password": "another9x"}).json()
    other = {"Authorization": f"Bearer {token['access_token']}"}

    attempts = [
        ("get", f"/api/v1/assistant/sessions/{session_id}", None),
        ("put", f"/api/v1/assistant/sessions/{session_id}/requirements", {"requirements": {"primary_use": "gaming"}}),
        ("post", f"/api/v1/assistant/sessions/{session_id}/research", None),
        ("get", f"/api/v1/assistant/sessions/{session_id}/activity", None),
        ("patch", f"/api/v1/cart/items/{item_id}", {"quantity": 2}),
        ("delete", f"/api/v1/cart/items/{item_id}", None),
        ("get", f"/api/v1/cart/items/{item_id}/price", None),
        ("post", "/api/v1/checkout/place", {"approval_id": approval_id}),
        ("get", f"/api/v1/orders/{order_id}", None),
        ("get", f"/api/v1/ownership/orders/{order_id}", None),
        ("post", f"/api/v1/ownership/orders/{order_id}/questions", {"question": "When does my warranty end?"}),
    ]
    for method, path, body in attempts:
        assert_error(client.request(method, path, headers=other, json=body), 404)

    assert client.get("/api/v1/receipts", headers=other).json() == []
    assert client.get("/api/v1/orders", headers=other).json() == []
    assert client.get("/api/v1/ownership", headers=other).json()["laptops"] == []
    assert client.get("/api/v1/assistant/sessions/" + session_id, headers=owner).status_code == 200


def test_malformed_input_gets_the_usual_error_shape(client, db):
    _, headers = ready(client, db)
    assert_error(client.get("/api/v1/orders/not-a-uuid", headers=headers), 422)
    assert_error(client.patch("/api/v1/cart/items/" + str(uuid.uuid4()), headers=headers, json={"quantity": 99}), 422)
    assert_error(client.post("/api/v1/ownership/orders/" + str(uuid.uuid4()) + "/questions", headers=headers,
                             json={"question": "x" * 301}), 422)
