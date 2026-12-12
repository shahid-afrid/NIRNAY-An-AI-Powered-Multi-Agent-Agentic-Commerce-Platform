import uuid
from decimal import Decimal

from pydantic import BaseModel

SANDBOX_NOTICE = "This is a sandbox checkout. No real order is placed with any shop and no money moves."


class CheckoutLine(BaseModel):
    variant_id: uuid.UUID
    sku: str
    name: str
    quantity: int
    unit_price: Decimal | None
    price_at_add: Decimal | None
    price_change: Decimal | None
    line_total: Decimal | None
    availability: str


class CheckoutSummary(BaseModel):
    lines: list[CheckoutLine]
    total: Decimal
    currency: str = "INR"
    blockers: list[str]
    notices: list[str]
    # Price changes since the laptops were added must be acknowledged before approval.
    requires_acknowledgement: bool
    # Changes whenever a line, quantity or price changes, so an approval can be tied to what was seen.
    fingerprint: str
    is_sandbox: bool = True
    sandbox_notice: str = SANDBOX_NOTICE
