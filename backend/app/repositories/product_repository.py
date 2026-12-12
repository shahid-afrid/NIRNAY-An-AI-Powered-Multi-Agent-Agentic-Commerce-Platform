import uuid

from sqlalchemy import Select, func, or_, select
from sqlalchemy.orm import Session, joinedload, selectinload

from app.models import Product, ProductVariant
from app.repositories.base import Repository
from app.schemas.product import VariantFilters

# Integrated graphics names that should not count as a dedicated GPU.
INTEGRATED_GPU_MARKERS = ("integrated", "iris", "uhd", "radeon graphics", "radeon 6", "radeon 7", "arc graphics")


class ProductRepository(Repository[Product]):
    model = Product

    def get_with_variants(self, product_id: uuid.UUID) -> Product | None:
        stmt = select(Product).options(selectinload(Product.variants)).where(Product.id == product_id)
        return self.db.scalar(stmt)

    def find(self, brand: str, family: str, model: str) -> Product | None:
        return self.db.scalar(
            select(Product).where(Product.brand == brand, Product.family == family, Product.model == model)
        )


class VariantRepository(Repository[ProductVariant]):
    model = ProductVariant

    def get_with_product(self, variant_id: uuid.UUID) -> ProductVariant | None:
        stmt = (
            select(ProductVariant)
            .options(joinedload(ProductVariant.product))
            .where(ProductVariant.id == variant_id)
        )
        return self.db.scalar(stmt)

    def sku_exists(self, sku: str) -> bool:
        return self.db.scalar(select(func.count()).where(ProductVariant.sku == sku)) > 0

    def search(self, filters: VariantFilters) -> tuple[list[ProductVariant], int]:
        stmt = self._filtered(filters)
        total = self.db.scalar(select(func.count()).select_from(stmt.subquery()))
        order = {
            "price_asc": (ProductVariant.listed_price.asc().nulls_last(),),
            "price_desc": (ProductVariant.listed_price.desc().nulls_last(),),
            "ram_desc": (ProductVariant.ram_gb.desc().nulls_last(),),
            "newest": (ProductVariant.created_at.desc(),),
        }[filters.sort]
        stmt = (
            stmt.options(joinedload(ProductVariant.product))
            .order_by(*order, ProductVariant.sku)
            .limit(filters.page_size)
            .offset((filters.page - 1) * filters.page_size)
        )
        return list(self.db.scalars(stmt)), total

    @staticmethod
    def _filtered(f: VariantFilters) -> Select:
        stmt = select(ProductVariant).join(Product)
        if f.brand:
            stmt = stmt.where(func.lower(Product.brand) == f.brand.strip().lower())
        if f.min_price is not None:
            stmt = stmt.where(ProductVariant.listed_price >= f.min_price)
        if f.max_price is not None:
            stmt = stmt.where(ProductVariant.listed_price <= f.max_price)
        if f.min_ram_gb is not None:
            stmt = stmt.where(ProductVariant.ram_gb >= f.min_ram_gb)
        if f.min_storage_gb is not None:
            stmt = stmt.where(ProductVariant.storage_gb >= f.min_storage_gb)
        if f.max_weight_kg is not None:
            stmt = stmt.where(ProductVariant.weight_kg <= f.max_weight_kg)
        if f.availability is not None:
            stmt = stmt.where(ProductVariant.availability == f.availability)
        if f.dedicated_gpu is not None:
            is_integrated = or_(
                ProductVariant.gpu.is_(None),
                *[func.lower(ProductVariant.gpu).contains(m) for m in INTEGRATED_GPU_MARKERS],
            )
            # Unknown GPU never counts as dedicated.
            stmt = stmt.where(~is_integrated if f.dedicated_gpu else is_integrated)
        return stmt
