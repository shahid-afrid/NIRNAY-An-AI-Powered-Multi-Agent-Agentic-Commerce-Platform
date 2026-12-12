import uuid
from datetime import UTC, datetime, timedelta
from decimal import Decimal

import pytest

from app.agents.shopping_agent import ShoppingAgent, price_insight
from app.core.errors import AppError, NotFoundError
from app.models import ProductPrice, User
from tests.test_shopping_workflow import laptop, sign_in

NOW = datetime(2026, 12, 11, tzinfo=UTC)


def seen(merchant, amount, days_ago):
    return ProductPrice(merchant=merchant, amount=Decimal(amount), observed_at=NOW - timedelta(days=days_ago))


def test_best_offer_is_the_lowest_fresh_price_per_shop():
    prices = [seen("Shop A", "66000", 40), seen("Shop A", "64000", 2), seen("Shop B", "65500", 5), seen("Shop C", "59000", 45)]
    insight = price_insight(uuid.uuid4(), prices, NOW)
    assert [(o.merchant, o.amount) for o in insight.offers] == [("Shop A", Decimal("64000")), ("Shop B", Decimal("65500"))]
    assert insight.best_offer.merchant == "Shop A"


def test_a_sale_above_the_recent_low_is_called_out():
    prices = [seen("Shop A", "58000", 60), seen("Shop A", "62000", 35), seen("Shop B", "64990", 1)]
    insight = price_insight(uuid.uuid4(), prices, NOW)
    assert insight.status == "above_recent_low"
    assert "₹6,990 more than the lowest price seen in 90 days (₹58,000)" in insight.note


def test_good_price_when_at_the_recent_low():
    prices = [seen("Shop A", "61000", 70), seen("Shop A", "60500", 20), seen("Shop B", "60000", 1)]
    assert price_insight(uuid.uuid4(), prices, NOW).status == "good_price"


def test_too_little_history_is_said_plainly():
    insight = price_insight(uuid.uuid4(), [seen("Shop A", "60000", 1)], NOW)
    assert insight.status == "not_enough_history" and "Too few prices" in insight.note
    assert price_insight(uuid.uuid4(), [seen("Shop A", "60000", 40)], NOW).status == "no_recent_offer"


def test_quantity_and_removal(client, db):
    variant = laptop(db)
    sign_in(client)
    user = db.query(User).one()
    agent = ShoppingAgent(db)
    cart = agent.add(user, variant.id)
    item_id = cart.items[0].item_id
    assert agent.set_quantity(user, item_id, 2).item_count == 2
    with pytest.raises(AppError) as exc:
        agent.set_quantity(user, item_id, 4)
    assert exc.value.code == "invalid_quantity"
    assert agent.remove(user, item_id).items == []
    with pytest.raises(NotFoundError):
        agent.remove(user, item_id)


def test_cannot_touch_another_customers_cart(client, db):
    variant = laptop(db)
    sign_in(client)
    owner = db.query(User).one()
    item_id = ShoppingAgent(db).add(owner, variant.id).items[0].item_id
    stranger = User(email="z@example.com", full_name="Zoya", password_hash="x")
    db.add(stranger)
    db.commit()
    with pytest.raises(NotFoundError):
        ShoppingAgent(db).set_quantity(stranger, item_id, 2)
