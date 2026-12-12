import threading

from sqlalchemy.orm import Session

from app.models import Order, Payment, ProductVariant, User
from app.schemas.order import PlaceOrderRequest
from app.services.order_service import OrderService
from tests.test_checkout_approval import ready
from tests.test_sandbox_checkout import approve


def place(client, headers, approval_id, key, outcome="success"):
    return client.post("/api/v1/checkout/place", headers={**headers, "Idempotency-Key": key},
                       json={"approval_id": approval_id, "simulate_outcome": outcome})


def test_a_repeated_request_returns_the_first_order(client, db):
    variant, headers = ready(client, db)
    approval_id = approve(client, headers)
    first = place(client, headers, approval_id, "order-attempt-0001")
    again = place(client, headers, approval_id, "order-attempt-0001")

    assert first.status_code == 201 and "Idempotent-Replayed" not in first.headers
    assert again.status_code == 200 and again.headers["Idempotent-Replayed"] == "true"
    assert again.json()["id"] == first.json()["id"]
    db.expire_all()
    assert db.query(Order).count() == 1 and db.query(Payment).count() == 1
    assert db.get(ProductVariant, variant.id).sandbox_stock_units == 4


def test_a_key_cannot_be_reused_for_another_approval(client, db):
    _, headers = ready(client, db)
    first_approval = approve(client, headers)
    place(client, headers, first_approval, "order-attempt-0002", outcome="decline")
    second_approval = approve(client, headers)

    reused = place(client, headers, second_approval, "order-attempt-0002")
    assert reused.status_code == 409 and reused.json()["error"]["code"] == "idempotency_key_reused"


def test_a_declined_attempt_is_replayed_until_a_new_key_is_sent(client, db):
    _, headers = ready(client, db)
    approval_id = approve(client, headers)
    declined = place(client, headers, approval_id, "order-attempt-0003", outcome="decline")
    replayed = place(client, headers, approval_id, "order-attempt-0003")
    assert replayed.json()["id"] == declined.json()["id"] and replayed.json()["status"] == "failed"

    retried = place(client, headers, approval_id, "order-attempt-0004")
    assert retried.status_code == 201 and retried.json()["status"] == "confirmed"


def test_two_simultaneous_requests_with_one_key_make_one_order(client, db):
    from app.db.session import engine

    variant, headers = ready(client, db)
    approval_id = approve(client, headers)
    user_id = db.query(User).one().id
    results = []
    start = threading.Barrier(2)

    def send():
        with Session(engine) as session:
            start.wait()
            order, replayed = OrderService(session).place(
                session.get(User, user_id), PlaceOrderRequest(approval_id=approval_id), "order-attempt-0005")
            results.append((order.id, replayed))

    threads = [threading.Thread(target=send) for _ in range(2)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join(10)

    assert sorted(replayed for _, replayed in results) == [False, True]
    assert len({order_id for order_id, _ in results}) == 1
    db.expire_all()
    assert db.query(Order).count() == 1 and db.query(Payment).count() == 1
    assert db.get(ProductVariant, variant.id).sandbox_stock_units == 4


def test_short_keys_are_rejected(client, db):
    _, headers = ready(client, db)
    response = place(client, headers, approve(client, headers), "short")
    assert response.status_code == 422
