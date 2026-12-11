"""Model tests against a real PostgreSQL test database."""

import uuid
from datetime import UTC, datetime
from decimal import Decimal

import pytest
from sqlalchemy import inspect
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.db.base import Base
from app.db.session import engine
from app.models import Cart, CartItem, Product, ProductEvidence, ProductVariant, User

EXPECTED_TABLES = {
    "users", "user_profiles", "products", "product_variants", "product_evidence",
    "carts", "cart_items", "orders", "order_items", "decision_receipts",
}


@pytest.fixture()
def db():
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    with Session(engine) as session:
        yield session
    Base.metadata.drop_all(engine)


def make_variant(db: Session) -> ProductVariant:
    product = Product(brand="Acme", family="Test", model="T1")
    variant = ProductVariant(product=product, sku=f"SKU-{uuid.uuid4().hex[:8]}", variant_name="T1 16GB")
    db.add(variant)
    db.commit()
    return variant


def test_all_core_tables_are_created(db):
    assert EXPECTED_TABLES <= set(inspect(engine).get_table_names())


def test_email_must_be_lowercase(db):
    db.add(User(email="Mixed@Example.com", full_name="X", password_hash="h"))
    with pytest.raises(IntegrityError):
        db.commit()


def test_evidence_status_is_constrained(db):
    variant = make_variant(db)
    db.add(ProductEvidence(variant=variant, claim="ram_gb", claim_value="16", source_name="test",
                           retrieved_at=datetime.now(UTC), status="probably"))
    with pytest.raises(IntegrityError):
        db.commit()


def test_cart_rejects_duplicate_variant_and_zero_quantity(db):
    user = User(email="a@example.com", full_name="A", password_hash="h")
    variant = make_variant(db)
    db.add(user)
    db.flush()
    user_cart = Cart(user_id=user.id)
    db.add(user_cart)
    db.add(CartItem(cart=user_cart, variant_id=variant.id, quantity=1))
    db.commit()

    db.add(CartItem(cart=user_cart, variant_id=variant.id, quantity=2))
    with pytest.raises(IntegrityError):
        db.commit()
    db.rollback()

    db.add(CartItem(cart=user_cart, variant_id=variant.id, quantity=0))
    with pytest.raises(IntegrityError):
        db.commit()


def test_variant_price_must_be_positive(db):
    product = Product(brand="Acme", family="Test", model="T2")
    db.add(ProductVariant(product=product, sku="NEG-1", variant_name="bad", listed_price=Decimal("-1")))
    with pytest.raises(IntegrityError):
        db.commit()
