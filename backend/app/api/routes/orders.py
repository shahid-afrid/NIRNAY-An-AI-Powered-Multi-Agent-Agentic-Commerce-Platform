import uuid

from fastapi import APIRouter

from app.api.deps import CurrentUser, DbSession
from app.schemas.order import OrderRead, OrderSummary
from app.services.order_service import OrderService

router = APIRouter(prefix="/orders", tags=["orders"])


@router.get("", response_model=list[OrderSummary])
def list_orders(user: CurrentUser, db: DbSession):
    """The signed-in customer's sandbox orders and declined attempts, newest first."""
    return OrderService(db).history(user)


@router.get("/{order_id}", response_model=OrderRead)
def get_order(order_id: uuid.UUID, user: CurrentUser, db: DbSession):
    """One order with the prices paid and its latest sandbox payment."""
    return OrderService(db).get(user, order_id)
