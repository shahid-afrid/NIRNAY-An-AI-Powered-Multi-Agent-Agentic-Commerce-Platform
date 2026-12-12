from fastapi import APIRouter

from app.api.deps import CurrentUser, DbSession
from app.schemas.checkout import ApprovalRead, ApprovalRequest, CheckoutSummary
from app.services.checkout_service import CheckoutService

router = APIRouter(prefix="/checkout", tags=["checkout"])


@router.get("/summary", response_model=CheckoutSummary)
def checkout_summary(user: CurrentUser, db: DbSession):
    """Today's prices and stock for everything in the cart, with blockers and changes since adding.

    Reading the summary never places an order or starts a payment.
    """
    return CheckoutService(db).prepare(user)


@router.post("/approve", response_model=ApprovalRead, status_code=201)
def approve_checkout(payload: ApprovalRequest, user: CurrentUser, db: DbSession):
    """Record the customer's explicit approval of the summary they reviewed.

    The approval is tied to that exact summary, lasts 15 minutes and is used once. It does not
    place an order or take a payment by itself.
    """
    return CheckoutService(db).approve(user, payload)
