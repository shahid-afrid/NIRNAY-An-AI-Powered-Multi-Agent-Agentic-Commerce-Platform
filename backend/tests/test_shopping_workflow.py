from datetime import UTC, datetime
from decimal import Decimal

from app.llm.errors import LLMTimeoutError
from app.models import CartItem, Product, ProductEvidence, ProductVariant
from app.schemas.product import KEY_SPECS
from tests.fakes.llm import ScriptedLLM

SLOW = LLMTimeoutError("slow")
SPECS = dict(processor="Intel Core Ultra 5 125H", cpu_cores=14, ram_gb=16, storage_gb=512, gpu="Intel Arc Graphics",
             display_size_in=Decimal("14"), battery_wh=Decimal("57"), weight_kg=Decimal("1.46"),
             listed_price=Decimal("65000"), availability="in_stock", sandbox_stock_units=5)


def sign_in(client):
    client.post("/api/v1/auth/register", json={"email": "s@example.com", "full_name": "Sana", "password": "shopping9x"})
    token = client.post("/api/v1/auth/login", json={"email": "s@example.com", "password": "shopping9x"}).json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def laptop(db, verified=True, **overrides):
    variant = ProductVariant(product=Product(brand="Lenovo", family="IdeaPad Slim 5", model="14IMH9"),
                             sku="LEN-16", variant_name="Core Ultra 5 / 16GB / 512GB", **{**SPECS, **overrides})
    db.add(variant)
    db.flush()
    if verified:
        for spec in KEY_SPECS:
            db.add(ProductEvidence(variant_id=variant.id, claim=spec, claim_value=str(getattr(variant, spec)),
                                   source_name="Lenovo PSREF", retrieved_at=datetime.now(UTC), status="verified"))
    db.commit()
    return variant


def buy(client, headers, **extra):
    from app.llm.client import get_optional_llm_client
    from app.main import app

    app.dependency_overrides[get_optional_llm_client] = lambda: ScriptedLLM(
        {"primary_use": "programming", "budget_max_inr": 70000}, SLOW, SLOW)
    return client.post("/api/v1/assistant/journey", headers=headers,
                       json={"message": "Coding laptop under 70k", "goal": "buy", **extra}).json()


def test_buy_verdict_goes_straight_to_the_cart(client, db):
    variant = laptop(db)
    body = buy(client, sign_in(client))
    assert body["decision"]["verdict"]["verdict"] == "BUY"
    assert [s["agent"] for s in body["steps"]] == ["intent", "research", "decision", "shopping", "checkout"]
    line = body["cart"]["items"][0]
    assert line["sku"] == "LEN-16" and line["quantity"] == 1
    assert Decimal(line["price_at_add"]) == Decimal("65000") and line["receipt_id"] == body["receipt_id"]
    assert db.query(CartItem).one().variant_id == variant.id


def test_other_verdicts_wait_for_the_customer(client, db):
    laptop(db, verified=False)
    headers = sign_in(client)
    body = buy(client, headers)
    assert body["decision"]["verdict"]["verdict"] == "WAIT"
    assert body["awaiting"] == "confirm_despite_verdict" and body["cart"] is None
    assert db.query(CartItem).count() == 0

    body = buy(client, headers, confirm_despite_verdict=True)
    assert body["cart"]["item_count"] == 1


def test_buying_again_does_not_add_a_duplicate(client, db):
    laptop(db)
    headers = sign_in(client)
    buy(client, headers)
    body = buy(client, headers)
    assert body["cart"]["item_count"] == 1 and db.query(CartItem).count() == 1


def test_out_of_stock_is_not_added(client, db):
    import pytest

    from app.core.errors import ConflictError
    from app.models import User
    from app.services.cart_service import CartService

    variant = laptop(db, verified=False, availability="out_of_stock")
    body = buy(client, sign_in(client), confirm_despite_verdict=True)
    assert body["awaiting"] == "change_requirements"  # research already leaves it out

    # Stock can also run out between the decision and the cart.
    user = db.query(User).one()
    with pytest.raises(ConflictError) as exc:
        CartService(db).add(user, variant.id)
    assert exc.value.code == "out_of_stock"
    assert db.query(CartItem).count() == 0
