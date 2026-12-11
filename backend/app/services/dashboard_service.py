from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import Cart, CartItem, DecisionReceipt, Order, User
from app.schemas.dashboard import DashboardSummary
from app.schemas.user import UserRead


class DashboardService:
    def __init__(self, db: Session):
        self.db = db

    def summary(self, user: User) -> DashboardSummary:
        receipts = self.db.scalar(
            select(func.count()).select_from(DecisionReceipt).where(DecisionReceipt.user_id == user.id)
        )
        orders = self.db.scalar(select(func.count()).select_from(Order).where(Order.user_id == user.id))
        cart_items = self.db.scalar(
            select(func.coalesce(func.sum(CartItem.quantity), 0))
            .join(Cart, CartItem.cart_id == Cart.id)
            .where(Cart.user_id == user.id)
        )
        return DashboardSummary(
            user=UserRead.model_validate(user),
            customer_type=user.profile.customer_type if user.profile else None,
            decision_receipts=receipts or 0,
            orders=orders or 0,
            cart_items=int(cart_items or 0),
        )
