from datetime import UTC, datetime, timedelta
from decimal import Decimal

from app.models import Order, ProductEvidence
from tests.test_shopping_workflow import laptop, sign_in


def test_summary_revalidates_and_fingerprints(client, db):
    variant = laptop(db)
    headers = sign_in(client)
    client.post("/api/v1/cart/items", headers=headers, json={"variant_id": str(variant.id)})

    first = client.get("/api/v1/checkout/summary", headers=headers).json()
    assert first["blockers"] == [] and first["requires_acknowledgement"] is False
    assert Decimal(first["total"]) == Decimal("65000") and first["is_sandbox"] is True

    variant.listed_price = Decimal("63990")
    db.commit()
    second = client.get("/api/v1/checkout/summary", headers=headers).json()
    assert second["requires_acknowledgement"] is True
    assert Decimal(second["lines"][0]["price_change"]) == Decimal("-1010")
    assert any("₹1,010 down since you added it" in n for n in second["notices"])
    assert second["fingerprint"] != first["fingerprint"]
    assert client.get("/api/v1/checkout/summary", headers=headers).json()["fingerprint"] == second["fingerprint"]
    assert db.query(Order).count() == 0


def test_summary_needs_sign_in(client, db):
    assert client.get("/api/v1/checkout/summary").status_code == 401


def test_summary_says_when_the_price_on_record_is_not_current(client, db):
    variant = laptop(db)
    price = db.query(ProductEvidence).filter_by(variant_id=variant.id, claim="listed_price").one()
    price.retrieved_at = datetime.now(UTC) - timedelta(days=45)
    db.commit()
    headers = sign_in(client)
    client.post("/api/v1/cart/items", headers=headers, json={"variant_id": str(variant.id)})

    summary = client.get("/api/v1/checkout/summary", headers=headers).json()
    assert summary["blockers"] == [] and summary["requires_acknowledgement"] is False
    assert any("more than 30 days old, so it may not be today's shop price" in n for n in summary["notices"])


def test_summary_is_quiet_about_a_current_price(client, db):
    variant = laptop(db)
    headers = sign_in(client)
    client.post("/api/v1/cart/items", headers=headers, json={"variant_id": str(variant.id)})

    assert client.get("/api/v1/checkout/summary", headers=headers).json()["notices"] == []
