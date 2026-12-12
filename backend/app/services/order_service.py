from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.models import Order, User


class OrderService:
    def __init__(self, db: Session):
        self.db = db

    def recent(self, user: User, limit: int = 10) -> list[Order]:
        return list(self.db.scalars(
            select(Order)
            .where(Order.user_id == user.id)
            .options(selectinload(Order.items))
            .order_by(Order.created_at.desc())
            .limit(limit)
        ))
