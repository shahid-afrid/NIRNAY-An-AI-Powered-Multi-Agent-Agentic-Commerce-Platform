import uuid

from sqlalchemy.orm import Session

from app.core.errors import ConflictError, NotFoundError
from app.db.transaction import transaction
from app.models import Product, ProductVariant
from app.repositories.product_repository import ProductRepository, VariantRepository
from app.schemas.product import (
    ProductCreate,
    VariantCreate,
    VariantFilters,
    VariantPage,
    VariantWithProduct,
)


def to_variant_with_product(variant: ProductVariant) -> VariantWithProduct:
    data = {c.key: getattr(variant, c.key) for c in ProductVariant.__table__.columns}
    product = variant.product
    return VariantWithProduct(**data, brand=product.brand, family=product.family, model=product.model)


class CatalogueService:
    def __init__(self, db: Session):
        self.db = db
        self.products = ProductRepository(db)
        self.variants = VariantRepository(db)

    def create_product(self, data: ProductCreate) -> Product:
        if self.products.find(data.brand, data.family, data.model):
            raise ConflictError("This product already exists.", code="product_exists")
        self._check_skus(data.variants)
        product = Product(brand=data.brand, family=data.family, model=data.model, description=data.description)
        product.variants = [ProductVariant(**v.model_dump()) for v in data.variants]
        with transaction(self.db):
            self.products.add(product)
        return product

    def add_variant(self, product_id: uuid.UUID, data: VariantCreate) -> ProductVariant:
        product = self.products.get(product_id)
        if product is None:
            raise NotFoundError("Product not found.")
        self._check_skus([data])
        variant = ProductVariant(product_id=product.id, **data.model_dump())
        with transaction(self.db):
            self.variants.add(variant)
        return variant

    def get_product(self, product_id: uuid.UUID) -> Product:
        product = self.products.get_with_variants(product_id)
        if product is None:
            raise NotFoundError("Product not found.")
        return product

    def get_variant(self, variant_id: uuid.UUID) -> VariantWithProduct:
        variant = self.variants.get_with_product(variant_id)
        if variant is None:
            raise NotFoundError("Laptop configuration not found.")
        return to_variant_with_product(variant)

    def search(self, filters: VariantFilters) -> VariantPage:
        items, total = self.variants.search(filters)
        return VariantPage(
            items=[to_variant_with_product(v) for v in items],
            total=total,
            page=filters.page,
            page_size=filters.page_size,
        )

    def _check_skus(self, variants: list[VariantCreate]) -> None:
        skus = [v.sku for v in variants]
        if len(skus) != len(set(skus)) or any(self.variants.sku_exists(s) for s in skus):
            raise ConflictError("A variant with this SKU already exists.", code="sku_exists")

    def set_sandbox_stock(self, variant_id: uuid.UUID, units: int) -> ProductVariant:
        variant = self.db.get(ProductVariant, variant_id)
        if variant is None:
            raise NotFoundError("Laptop configuration not found.")
        with transaction(self.db):
            variant.sandbox_stock_units = units
        return variant
