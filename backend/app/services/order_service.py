"""Sandbox order placement.

An order needs an approval the customer gave for this exact summary. Stock is locked and taken,
the sandbox provider is charged and the order confirmed in one transaction; a declined payment
puts the stock back and keeps the cart. The approval row is locked too, so two clicks cannot
place two orders.
"""

import uuid
from datetime import UTC, datetime

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.core.errors import ConflictError, NotFoundError
from app.models import CheckoutApproval, Order, OrderItem, Payment, ProductVariant, User
from app.schemas.order import OrderItemRead, OrderRead, PaymentRead, PlaceOrderRequest
from app.services.cart_service import CartService
from app.services.checkout_service import CheckoutService
from app.services.inventory_service import InventoryService
from app.services.payment_service import SandboxPaymentProvider


class OrderService:
    def __init__(self, db: Session, provider: SandboxPaymentProvider | None = None):
        self.db = db
        self.provider = provider or SandboxPaymentProvider()

    def recent(self, user: User, limit: int = 10) -> list[Order]:
        return list(self.db.scalars(
            select(Order)
            .where(Order.user_id == user.id)
            .options(selectinload(Order.items))
            .order_by(Order.created_at.desc())
            .limit(limit)
        ))

    def to_read(self, order: Order) -> OrderRead:
        payment = self.db.scalar(select(Payment).where(Payment.order_id == order.id).order_by(Payment.created_at.desc()))
        return OrderRead(
            id=order.id, status=order.status, total_amount=order.total_amount, currency=order.currency,
            created_at=order.created_at, is_sandbox=order.is_sandbox,
            items=[OrderItemRead.model_validate(i) for i in order.items],
            payment=PaymentRead.model_validate(payment) if payment else None,
        )

    def _approval(self, user: User, approval_id: uuid.UUID) -> CheckoutApproval:
        approval = self.db.scalar(
            select(CheckoutApproval).where(CheckoutApproval.id == approval_id).with_for_update()
        )
        if approval is None or approval.user_id != user.id:
            raise NotFoundError("Approval not found.")
        if approval.used_at is not None:
            raise ConflictError("This approval has already been used for an order.", code="approval_used")
        if approval.expires_at <= datetime.now(UTC):
            raise ConflictError("This approval has expired. Review the order and approve it again.",
                                code="approval_expired")
        return approval

    def place(self, user: User, request: PlaceOrderRequest) -> OrderRead:
        try:
            order = self._place(user, request)
            self.db.commit()
        except Exception:
            self.db.rollback()
            raise
        return self.to_read(order)

    def _place(self, user: User, request: PlaceOrderRequest) -> Order:
        approval = self._approval(user, request.approval_id)
        summary = CheckoutService(self.db).prepare(user)
        if summary.blockers:
            raise ConflictError(" ".join(summary.blockers), code="checkout_blocked")
        if summary.fingerprint != approval.fingerprint:
            raise ConflictError("The order changed after you approved it. Review it and approve it again.",
                                code="summary_changed")

        wanted = {line.variant_id: line.quantity for line in summary.lines}
        inventory = InventoryService(self.db)
        inventory.take(wanted)  # locks the rows; raises before anything is written if stock fell short

        order = Order(
            user_id=user.id,
            idempotency_key=f"sandbox-{uuid.uuid4().hex}",
            status="pending",
            total_amount=summary.total,
            approval_id=approval.id,
            is_sandbox=True,
        )
        order.items = [
            OrderItem(variant_id=line.variant_id, variant_name_snapshot=line.name[:200],
                      unit_price=line.unit_price, quantity=line.quantity)
            for line in summary.lines
        ]
        self.db.add(order)
        self.db.flush()

        result = self.provider.charge(summary.total, request.simulate_outcome)
        self.db.add(Payment(order_id=order.id, user_id=user.id, provider=self.provider.name, status=result.status,
                            amount=summary.total, reference=result.reference, failure_reason=result.failure_reason))
        if result.status == "succeeded":
            order.status = "confirmed"
            approval.used_at = datetime.now(UTC)
            cart = CartService(self.db).get_or_create(user)
            for item in list(cart.items):
                self.db.delete(item)
        else:
            order.status = "failed"
            for variant_id, quantity in wanted.items():  # rows are still locked by this transaction
                self.db.get(ProductVariant, variant_id).sandbox_stock_units += quantity
        self.db.flush()
        return order


