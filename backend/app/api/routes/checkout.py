from fastapi import APIRouter

from app.api.deps import CurrentUser, DbSession
from app.schemas.checkout import ApprovalRead, ApprovalRequest, CheckoutSummary
from app.schemas.order import OrderRead, PlaceOrderRequest
from app.services.checkout_service import CheckoutService
from app.services.order_service import OrderService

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


@router.post("/place", response_model=OrderRead, status_code=201)
def place_order(payload: PlaceOrderRequest, user: CurrentUser, db: DbSession):
    """Place a sandbox order from an unused, unexpired approval of the current summary.

    The sandbox provider takes no card or bank details and no money moves. A declined
    (simulated) payment returns the order with status `failed`; stock and cart are unchanged.
    """
    return OrderService(db).place(user, payload)
