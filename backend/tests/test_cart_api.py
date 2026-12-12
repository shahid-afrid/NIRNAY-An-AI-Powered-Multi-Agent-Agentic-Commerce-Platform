import uuid
from datetime import UTC, datetime, timedelta
from decimal import Decimal

from app.models import ProductPrice
from tests.test_shopping_workflow import laptop, sign_in


def test_cart_lifecycle(client, db):
    variant = laptop(db)
    headers = sign_in(client)
    assert client.get("/api/v1/cart", headers=headers).json()["items"] == []

    added = client.post("/api/v1/cart/items", headers=headers, json={"variant_id": str(variant.id)})
    assert added.status_code == 201
    again = client.post("/api/v1/cart/items", headers=headers, json={"variant_id": str(variant.id)}).json()
    assert again["item_count"] == 1
    item_id = again["items"][0]["item_id"]
    assert Decimal(again["known_total"]) == Decimal("65000") and again["unknown_prices"] == 0

    updated = client.patch(f"/api/v1/cart/items/{item_id}", headers=headers, json={"quantity": 2}).json()
    assert updated["item_count"] == 2 and Decimal(updated["known_total"]) == Decimal("130000")
    assert client.patch(f"/api/v1/cart/items/{item_id}", headers=headers, json={"quantity": 9}).status_code == 422

    assert client.delete(f"/api/v1/cart/items/{item_id}", headers=headers).json()["items"] == []
    assert client.delete(f"/api/v1/cart/items/{item_id}", headers=headers).status_code == 404


def test_price_check_for_a_cart_item(client, db):
    variant = laptop(db)
    now = datetime.now(UTC)
    db.add_all([ProductPrice(variant_id=variant.id, merchant="Shop A", amount=Decimal(a), observed_at=now - timedelta(days=d))
                for a, d in (("61000", 50), ("64000", 20), ("65000", 1))])
    db.commit()
    headers = sign_in(client)
    item_id = client.post("/api/v1/cart/items", headers=headers, json={"variant_id": str(variant.id)}).json()["items"][0]["item_id"]
    insight = client.get(f"/api/v1/cart/items/{item_id}/price", headers=headers).json()
    assert insight["status"] == "above_recent_low" and insight["best_offer"]["merchant"] == "Shop A"


def test_cart_errors(client, db):
    headers = sign_in(client)
    missing = client.post("/api/v1/cart/items", headers=headers, json={"variant_id": str(uuid.uuid4())})
    assert missing.status_code == 404
    assert client.get("/api/v1/cart").status_code == 401
    variant = laptop(db, availability="out_of_stock")
    stock = client.post("/api/v1/cart/items", headers=headers, json={"variant_id": str(variant.id)})
    assert stock.status_code == 409 and stock.json()["error"]["code"] == "out_of_stock"
