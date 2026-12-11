from pydantic import BaseModel

from app.schemas.user import UserRead


class DashboardSummary(BaseModel):
    user: UserRead
    customer_type: str | None
    decision_receipts: int
    orders: int
    cart_items: int
