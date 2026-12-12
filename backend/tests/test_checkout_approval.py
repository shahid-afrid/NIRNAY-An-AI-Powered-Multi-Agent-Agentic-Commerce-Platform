from datetime import UTC, datetime, timedelta
from decimal import Decimal

from app.models import CheckoutApproval, Order
from tests.test_shopping_workflow import laptop, sign_in


def ready(client, db, **overrides):
    variant = laptop(db, **overrides)
    headers = sign_in(client)
    client.post("/api/v1/cart/items", headers=headers, json={"variant_id": str(variant.id)})
    return variant, headers


def summary(client, headers):
    return client.get("/api/v1/checkout/summary", headers=headers).json()


def test_approval_is_tied_to_what_was_reviewed(client, db):
    _, headers = ready(client, db)
    seen = summary(client, headers)
    response = client.post("/api/v1/checkout/approve", headers=headers,
                           json={"fingerprint": seen["fingerprint"], "approve": True})
    assert response.status_code == 201
    body = response.json()
    assert Decimal(body["total"]) == Decimal("65000") and body["is_sandbox"] is True
    approval = db.query(CheckoutApproval).one()
    assert approval.fingerprint == seen["fingerprint"] and approval.used_at is None
    assert timedelta(minutes=14) < approval.expires_at - datetime.now(UTC) <= timedelta(minutes=15)
    assert db.query(Order).count() == 0  # approving alone never orders


def test_approval_must_be_explicit(client, db):
    _, headers = ready(client, db)
    seen = summary(client, headers)
    for body in ({"fingerprint": seen["fingerprint"]}, {"fingerprint": seen["fingerprint"], "approve": False}):
        assert client.post("/api/v1/checkout/approve", headers=headers, json=body).status_code == 422
    assert db.query(CheckoutApproval).count() == 0


def test_changes_after_review_need_a_new_review(client, db):
    variant, headers = ready(client, db)
    seen = summary(client, headers)
    variant.listed_price = Decimal("66990")
    db.commit()
    stale = client.post("/api/v1/checkout/approve", headers=headers, json={"fingerprint": seen["fingerprint"], "approve": True})
    assert stale.status_code == 409 and stale.json()["error"]["code"] == "summary_changed"

    fresh = summary(client, headers)
    unacknowledged = client.post("/api/v1/checkout/approve", headers=headers,
                                 json={"fingerprint": fresh["fingerprint"], "approve": True})
    assert unacknowledged.json()["error"]["code"] == "acknowledgement_required"
    ok = client.post("/api/v1/checkout/approve", headers=headers,
                     json={"fingerprint": fresh["fingerprint"], "approve": True, "acknowledge_price_changes": True})
    assert ok.status_code == 201 and db.query(CheckoutApproval).one().acknowledged_changes is True


def test_blocked_checkout_cannot_be_approved(client, db):
    variant, headers = ready(client, db)
    variant.sandbox_stock_units = 0
    db.commit()
    seen = summary(client, headers)
    blocked = client.post("/api/v1/checkout/approve", headers=headers, json={"fingerprint": seen["fingerprint"], "approve": True})
    assert blocked.status_code == 409 and blocked.json()["error"]["code"] == "checkout_blocked"
