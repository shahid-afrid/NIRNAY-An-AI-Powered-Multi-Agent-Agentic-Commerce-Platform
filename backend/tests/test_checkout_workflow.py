from decimal import Decimal

from app.models import Order, OrderItem, User
from app.services.checkout_service import CheckoutService
from tests.test_shopping_workflow import buy, laptop, sign_in


def test_buy_journey_stops_for_approval_and_places_no_order(client, db):
    laptop(db)
    body = buy(client, sign_in(client))
    assert body["steps"][-1]["agent"] == "checkout"
    assert body["awaiting"] == "approval"
    checkout = body["checkout"]
    assert checkout["blockers"] == [] and Decimal(checkout["total"]) == Decimal("65000")
    assert checkout["is_sandbox"] is True and "No real order" in checkout["sandbox_notice"]
    assert db.query(Order).count() == 0


def test_price_change_since_adding_is_shown(client, db):
    variant = laptop(db)
    buy(client, sign_in(client))
    variant.listed_price = Decimal("67490")
    db.commit()
    summary = CheckoutService(db).prepare(db.query(User).one())
    assert summary.lines[0].price_change == Decimal("2490")
    assert any("₹2,490 up since you added it" in n for n in summary.notices)
    assert summary.total == Decimal("67490")


def test_unknown_price_or_stock_blocks_checkout(client, db):
    variant = laptop(db, verified=False)
    buy(client, sign_in(client), confirm_despite_verdict=True)
    variant.listed_price = None
    db.commit()
    summary = CheckoutService(db).prepare(db.query(User).one())
    assert any("has not been checked" in b for b in summary.blockers)

    variant.listed_price = Decimal("65000")
    variant.availability = "out_of_stock"
    db.commit()
    summary = CheckoutService(db).prepare(db.query(User).one())
    assert any("out of stock" in b for b in summary.blockers)


def test_empty_cart_is_a_blocker(client, db):
    sign_in(client)
    assert CheckoutService(db).prepare(db.query(User).one()).blockers == ["Your cart is empty."]


def test_tracking_lists_only_my_orders(client, db):
    variant = laptop(db)
    headers = sign_in(client)
    me = db.query(User).one()
    order = Order(user_id=me.id, idempotency_key="k1", status="confirmed", total_amount=Decimal("65000"))
    order.items.append(OrderItem(variant_id=variant.id, variant_name_snapshot="IdeaPad Slim 5 16GB",
                                 unit_price=Decimal("65000"), quantity=1))
    db.add(order)
    db.commit()
    body = client.post("/api/v1/assistant/journey", headers=headers, json={"goal": "track"}).json()
    assert [s["agent"] for s in body["steps"]] == ["ownership"]
    orders = body["ownership"]["orders"]
    assert len(orders) == 1 and orders[0]["is_sandbox"] is True and orders[0]["items"][0]["quantity"] == 1

    client.post("/api/v1/auth/register", json={"email": "o@example.com", "full_name": "Om", "password": "another9x"})
    token = client.post("/api/v1/auth/login", json={"email": "o@example.com", "password": "another9x"}).json()["access_token"]
    other = client.post("/api/v1/assistant/journey", headers={"Authorization": f"Bearer {token}"}, json={"goal": "track"})
    assert other.json()["ownership"]["orders"] == []
