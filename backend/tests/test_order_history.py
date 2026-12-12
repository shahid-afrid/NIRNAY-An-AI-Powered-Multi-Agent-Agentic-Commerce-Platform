from app.models import ProductVariant
from tests.test_checkout_approval import ready
from tests.test_sandbox_checkout import approve, place


def test_history_lists_orders_and_declined_attempts_newest_first(client, db):
    variant, headers = ready(client, db)
    approval_id = approve(client, headers)
    declined = place(client, headers, approval_id, outcome="decline").json()
    confirmed = place(client, headers, approval_id).json()

    history = client.get("/api/v1/orders", headers=headers).json()
    assert [o["id"] for o in history] == [confirmed["id"], declined["id"]]
    assert [o["status"] for o in history] == ["confirmed", "failed"]
    assert history[0]["title"].startswith("Lenovo IdeaPad Slim 5") and history[0]["item_count"] == 1
    assert history[0]["is_sandbox"] is True

    detail = client.get(f"/api/v1/orders/{confirmed['id']}", headers=headers).json()
    assert detail["payment"]["reference"].startswith("SBX-")
    assert detail["items"][0]["unit_price"] == str(db.get(ProductVariant, variant.id).listed_price)


def test_orders_are_private(client, db):
    _, headers = ready(client, db)
    order = place(client, headers, approve(client, headers)).json()
    client.post("/api/v1/auth/register", json={"email": "p@example.com", "full_name": "Priya", "password": "another9x"})
    token = client.post("/api/v1/auth/login", json={"email": "p@example.com", "password": "another9x"}).json()["access_token"]
    other = {"Authorization": f"Bearer {token}"}
    assert client.get("/api/v1/orders", headers=other).json() == []
    assert client.get(f"/api/v1/orders/{order['id']}", headers=other).status_code == 404
    assert client.get("/api/v1/orders").status_code == 401
