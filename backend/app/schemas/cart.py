import uuid
from decimal import Decimal

from pydantic import BaseModel


class CartLine(BaseModel):
    item_id: uuid.UUID
    variant_id: uuid.UUID
    sku: str
    name: str
    quantity: int
    price_at_add: Decimal | None
    current_price: Decimal | None
    availability: str
    price_changed: bool
    receipt_id: uuid.UUID | None


class CartView(BaseModel):
    cart_id: uuid.UUID
    items: list[CartLine]
    item_count: int
    known_total: Decimal
    unknown_prices: int
