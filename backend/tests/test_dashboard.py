from decimal import Decimal

from app.models import Order, User


def auth_headers(client, email="meera@example.com"):
    client.post("/api/v1/auth/register", json={"email": email, "full_name": "Meera Iyer", "password": "ledger42x"})
    token = client.post("/api/v1/auth/login", json={"email": email, "password": "ledger42x"}).json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def test_new_user_has_empty_summary(client):
    response = client.get("/api/v1/dashboard/summary", headers=auth_headers(client))
    assert response.status_code == 200
    body = response.json()
    assert body["user"]["full_name"] == "Meera Iyer"
    assert (body["decision_receipts"], body["orders"], body["cart_items"]) == (0, 0, 0)


def test_summary_counts_only_own_orders(client, db):
    mine = auth_headers(client)
    auth_headers(client, email="other@example.com")
    other = db.query(User).filter_by(email="other@example.com").one()
    db.add(Order(user_id=other.id, idempotency_key="k1", total_amount=Decimal("50000")))
    db.commit()
    assert client.get("/api/v1/dashboard/summary", headers=mine).json()["orders"] == 0


def test_summary_requires_login(client):
    assert client.get("/api/v1/dashboard/summary").status_code == 401
