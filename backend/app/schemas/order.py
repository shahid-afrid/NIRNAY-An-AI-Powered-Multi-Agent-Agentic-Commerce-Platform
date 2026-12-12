import uuid
from datetime import datetime
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, ConfigDict

from app.schemas.checkout import SANDBOX_NOTICE


class PlaceOrderRequest(BaseModel):
    approval_id: uuid.UUID
    # Sandbox only: lets a customer see how a declined payment is handled.
    simulate_outcome: Literal["success", "decline"] = "success"


class OrderItemRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    variant_id: uuid.UUID
    variant_name_snapshot: str
    unit_price: Decimal
    quantity: int


class PaymentRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    provider: str
    status: str
    amount: Decimal
    reference: str
    failure_reason: str | None


class OrderRead(BaseModel):
    id: uuid.UUID
    status: str
    total_amount: Decimal
    currency: str
    created_at: datetime
    items: list[OrderItemRead]
    payment: PaymentRead | None
    is_sandbox: bool = True
    sandbox_notice: str = SANDBOX_NOTICE


class OrderSummary(BaseModel):
    id: uuid.UUID
    status: str
    total_amount: Decimal
    currency: str
    created_at: datetime
    is_sandbox: bool
    item_count: int
    title: str
