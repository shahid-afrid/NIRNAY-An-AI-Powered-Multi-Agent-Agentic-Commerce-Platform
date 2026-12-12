"""Sandbox store inventory with row locking.

Two customers must never both buy the last unit. `take` locks the variant rows (in a fixed order,
so two checkouts cannot deadlock), checks every quantity and only then decrements, all inside the
caller's transaction. A second checkout waits for the first to finish and then sees the new count.
"""

import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.errors import ConflictError
from app.models import ProductVariant


def stock_problem(variant: ProductVariant, quantity: int) -> str | None:
    name = f"{variant.product.brand} {variant.product.family} ({variant.variant_name})"
    if variant.sandbox_stock_units is None:
        return f"{name} is not sold in the NIRNAY sandbox store."
    if variant.sandbox_stock_units == 0:
        return f"{name} is sold out in the sandbox store."
    if variant.sandbox_stock_units < quantity:
        return f"Only {variant.sandbox_stock_units} of {name} left in the sandbox store."
    return None


class InventoryService:
    def __init__(self, db: Session):
        self.db = db

    def lock(self, variant_ids: list[uuid.UUID]) -> dict[uuid.UUID, ProductVariant]:
        rows = self.db.scalars(
            select(ProductVariant)
            .where(ProductVariant.id.in_(variant_ids))
            .order_by(ProductVariant.id)
            .with_for_update()
            .execution_options(populate_existing=True)
        ).all()
        return {row.id: row for row in rows}

    def take(self, wanted: dict[uuid.UUID, int]) -> None:
        """Lock, check and decrement. Raises without changing anything if any line falls short."""
        rows = self.lock(list(wanted))
        problems = [p for vid, qty in wanted.items() if (p := stock_problem(rows[vid], qty))]
        if problems:
            raise ConflictError(" ".join(problems), code="insufficient_stock")
        for vid, qty in wanted.items():
            rows[vid].sandbox_stock_units -= qty
