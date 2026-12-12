import threading
import time

import pytest
from sqlalchemy.orm import Session

from app.core.errors import ConflictError
from app.models import ProductVariant, User
from app.services.checkout_service import CheckoutService
from app.services.inventory_service import InventoryService
from tests.test_shopping_workflow import laptop, sign_in


def test_take_decrements_only_when_every_line_has_stock(db):
    a = laptop(db, sandbox_stock_units=2)
    InventoryService(db).take({a.id: 2})
    db.commit()
    assert db.get(ProductVariant, a.id).sandbox_stock_units == 0
    with pytest.raises(ConflictError) as exc:
        InventoryService(db).take({a.id: 1})
    assert exc.value.code == "insufficient_stock" and "sold out" in exc.value.message


def test_not_stocked_is_not_sellable(db):
    a = laptop(db, sandbox_stock_units=None)
    with pytest.raises(ConflictError) as exc:
        InventoryService(db).take({a.id: 1})
    assert "not sold in the NIRNAY sandbox store" in exc.value.message


def test_two_buyers_cannot_both_get_the_last_unit(db):
    from app.db.session import engine

    variant_id = laptop(db, sandbox_stock_units=1).id
    db.close()
    first_locked = threading.Event()
    outcomes = {}

    def first_buyer():
        with Session(engine) as session:
            InventoryService(session).take({variant_id: 1})
            first_locked.set()
            time.sleep(0.5)  # hold the row lock while the second buyer tries
            session.commit()
            outcomes["first"] = "bought"

    def second_buyer():
        first_locked.wait(5)
        with Session(engine) as session:
            try:
                InventoryService(session).take({variant_id: 1})
                session.commit()
                outcomes["second"] = "bought"
            except ConflictError:
                session.rollback()
                outcomes["second"] = "refused"

    threads = [threading.Thread(target=first_buyer), threading.Thread(target=second_buyer)]
    for t in threads:
        t.start()
    for t in threads:
        t.join(10)
    assert outcomes == {"first": "bought", "second": "refused"}
    with Session(engine) as session:
        assert session.get(ProductVariant, variant_id).sandbox_stock_units == 0


def test_cart_and_checkout_respect_stock(client, db):
    variant = laptop(db, sandbox_stock_units=2)
    headers = sign_in(client)
    item_id = client.post("/api/v1/cart/items", headers=headers, json={"variant_id": str(variant.id)}).json()["items"][0]["item_id"]
    too_many = client.patch(f"/api/v1/cart/items/{item_id}", headers=headers, json={"quantity": 3})
    assert too_many.status_code == 409 and "Only 2" in too_many.json()["error"]["message"]

    variant.sandbox_stock_units = 0
    db.commit()
    summary = CheckoutService(db).prepare(db.query(User).one())
    assert any("sold out" in b for b in summary.blockers)


def test_seeded_laptops_have_sandbox_stock(db):
    from datetime import UTC, datetime

    from app.seed.load_catalogue import SANDBOX_STOCK_UNITS, load

    load(db, now=datetime(2026, 12, 11, tzinfo=UTC))
    assert {v.sandbox_stock_units for v in db.query(ProductVariant).all()} == {SANDBOX_STOCK_UNITS}


def test_admin_sets_sandbox_stock(client, db, monkeypatch):
    from app.core.config import get_settings

    monkeypatch.setattr(get_settings(), "catalogue_admin_key", "test-admin-key-123")
    variant = laptop(db)
    url = f"/api/v1/catalogue/variants/{variant.id}/sandbox-stock"
    assert client.put(url, json={"units": 3}).status_code in (401, 403)
    response = client.put(url, json={"units": 3}, headers={"X-Admin-Key": "test-admin-key-123"})
    assert response.status_code == 200 and response.json()["sandbox_stock_units"] == 3
    assert client.put(url, json={"units": -1}, headers={"X-Admin-Key": "test-admin-key-123"}).status_code == 422
