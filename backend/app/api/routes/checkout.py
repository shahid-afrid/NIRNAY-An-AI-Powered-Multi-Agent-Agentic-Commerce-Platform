from fastapi import APIRouter

from app.api.deps import CurrentUser, DbSession
from app.schemas.checkout import CheckoutSummary
from app.services.checkout_service import CheckoutService

router = APIRouter(prefix="/checkout", tags=["checkout"])


@router.get("/summary", response_model=CheckoutSummary)
def checkout_summary(user: CurrentUser, db: DbSession):
    """Today's prices and stock for everything in the cart, with blockers and changes since adding.

    Reading the summary never places an order or starts a payment.
    """
    return CheckoutService(db).prepare(user)
