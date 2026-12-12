import threading
from datetime import UTC, datetime, timedelta
from decimal import Decimal

from sqlalchemy.orm import Session

from app.core.errors import AppError
from app.models import CartItem, CheckoutApproval, Order, Payment, ProductVariant, User
from app.schemas.order import PlaceOrderRequest
from app.services.order_service import OrderService
from tests.test_checkout_approval import ready, summary


def approve(client, headers, **extra):
    seen = summary(client, headers)
    response = client.post("/api/v1/checkout/approve", headers=headers,
                           json={"fingerprint": seen["fingerprint"], "approve": True, **extra})
    return response.json()["approval_id"]


def place(client, headers, approval_id, outcome="success"):
    return client.post("/api/v1/checkout/place", headers=headers,
                       json={"approval_id": approval_id, "simulate_outcome": outcome})


def test_successful_sandbox_order(client, db):
    variant, headers = ready(client, db)
    response = place(client, headers, approve(client, headers))
    assert response.status_code == 201
    order = response.json()
    assert order["status"] == "confirmed" and order["is_sandbox"] is True
    assert order["payment"]["status"] == "succeeded" and order["payment"]["reference"].startswith("SBX-")
    assert order["items"][0]["variant_name_snapshot"].startswith("Lenovo IdeaPad Slim 5")
    db.expire_all()
    assert db.get(ProductVariant, variant.id).sandbox_stock_units == 4
    assert db.query(CartItem).count() == 0
    assert db.query(CheckoutApproval).one().used_at is not None


def test_no_card_or_bank_details_exist_anywhere():
    columns = {c.name for c in Payment.__table__.columns} | {c.name for c in Order.__table__.columns}
    for word in ("card", "cvv", "pan", "upi", "account", "ifsc", "expiry"):
        assert not any(word in name for name in columns)


def test_declined_payment_keeps_stock_cart_and_approval(client, db):
    variant, headers = ready(client, db)
    approval_id = approve(client, headers)
    declined = place(client, headers, approval_id, outcome="decline").json()
    assert declined["status"] == "failed" and declined["payment"]["status"] == "failed"
    assert "No money moved" in declined["payment"]["failure_reason"]
    db.expire_all()
    assert db.get(ProductVariant, variant.id).sandbox_stock_units == 5
    assert db.query(CartItem).count() == 1

    retry = place(client, headers, approval_id).json()
    assert retry["status"] == "confirmed"


def test_an_approval_is_used_once(client, db):
    _, headers = ready(client, db)
    approval_id = approve(client, headers)
    assert place(client, headers, approval_id).status_code == 201
    again = place(client, headers, approval_id)
    assert again.status_code == 409 and again.json()["error"]["code"] == "approval_used"
    assert db.query(Order).count() == 1


def test_expired_or_outdated_approvals_are_refused(client, db):
    variant, headers = ready(client, db)
    approval_id = approve(client, headers)
    approval = db.query(CheckoutApproval).one()
    approval.expires_at = datetime.now(UTC) - timedelta(seconds=1)
    db.commit()
    assert place(client, headers, approval_id).json()["error"]["code"] == "approval_expired"

    fresh = approve(client, headers)
    variant.listed_price = Decimal("64000")
    db.commit()
    changed = place(client, headers, fresh)
    assert changed.status_code == 409 and changed.json()["error"]["code"] == "summary_changed"
    assert db.query(Order).count() == 0


def test_someone_elses_approval_is_not_found(client, db):
    _, headers = ready(client, db)
    approval_id = approve(client, headers)
    client.post("/api/v1/auth/register", json={"email": "p@example.com", "full_name": "Priya", "password": "another9x"})
    token = client.post("/api/v1/auth/login", json={"email": "p@example.com", "password": "another9x"}).json()["access_token"]
    assert place(client, {"Authorization": f"Bearer {token}"}, approval_id).status_code == 404


def test_double_click_places_one_order(client, db):
    from app.db.session import engine

    _, headers = ready(client, db)
    approval_id = approve(client, headers)
    user_id = db.query(User).one().id
    results = []
    start = threading.Barrier(2)

    def click():
        with Session(engine) as session:
            start.wait()
            try:
                OrderService(session).place(session.get(User, user_id), PlaceOrderRequest(approval_id=approval_id))
                results.append("placed")
            except AppError as exc:
                results.append(exc.code)

    threads = [threading.Thread(target=click) for _ in range(2)]
    for t in threads:
        t.start()
    for t in threads:
        t.join(10)
    assert sorted(results) == ["approval_used", "placed"]
    db.expire_all()
    assert db.query(Order).count() == 1
