import uuid
from decimal import Decimal

import pytest
from pydantic import ValidationError
from sqlalchemy.exc import IntegrityError

from app.models import Product, ProductPrice, ProductVariant
from app.schemas.product import VariantCreate, VariantRead


def test_out_of_range_specs_are_rejected():
    for bad in ({"ram_gb": 1}, {"weight_kg": "9"}, {"refresh_rate_hz": 1000}, {"display_resolution": "full hd"}):
        with pytest.raises(ValidationError):
            VariantCreate(sku="SKU-1", variant_name="Test variant", **bad)


def test_missing_key_specs_are_listed_not_filled():
    read = VariantRead(
        id=uuid.uuid4(), product_id=uuid.uuid4(), currency="INR",
        sku="SKU-2", variant_name="Partial", processor="Ryzen 5 7530U", ram_gb=16,
    )
    assert "gpu" in read.missing_specs and "listed_price" in read.missing_specs
    assert "ram_gb" not in read.missing_specs
    assert read.data_status == "unverified"


def test_same_laptop_can_have_several_configurations(db):
    product = Product(brand="Lenovo", family="IdeaPad Slim 5", model="14ABR8")
    product.variants = [
        ProductVariant(sku="L-16-512", variant_name="16GB / 512GB", ram_gb=16, storage_gb=512),
        ProductVariant(sku="L-8-512", variant_name="8GB / 512GB", ram_gb=8, storage_gb=512),
    ]
    db.add(product)
    db.commit()
    assert {v.ram_gb for v in db.get(Product, product.id).variants} == {8, 16}


def test_database_rejects_impossible_specs(db):
    product = Product(brand="Test", family="Bad", model="B1")
    db.add(ProductVariant(product=product, sku="BAD-1", variant_name="bad", ram_gb=1000))
    with pytest.raises(IntegrityError):
        db.commit()


def test_price_history_is_kept_newest_first(db):
    from datetime import UTC, datetime, timedelta

    product = Product(brand="Test", family="Prices", model="P1")
    variant = ProductVariant(product=product, sku="P-1", variant_name="base")
    now = datetime.now(UTC)
    variant.prices = [
        ProductPrice(merchant="Shop A", amount=Decimal("60000"), observed_at=now - timedelta(days=10)),
        ProductPrice(merchant="Shop A", amount=Decimal("57000"), observed_at=now),
    ]
    db.add(variant)
    db.commit()
    db.expire_all()
    assert [p.amount for p in db.get(ProductVariant, variant.id).prices] == [Decimal("57000"), Decimal("60000")]
