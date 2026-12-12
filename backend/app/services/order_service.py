"""Sandbox order placement.

An order needs an approval the customer gave for this exact summary. Stock is locked and taken,
the sandbox provider is charged and the order confirmed in one transaction; a declined payment
puts the stock back and keeps the cart. The approval row is locked too, so two clicks cannot
place two orders.

Idempotency: a request carrying an `Idempotency-Key` that already produced an order gets that
same order back, without charging or taking stock again, even when the retry arrives while the
first request is still running (it waits on the approval lock, then finds the order).
"""

import uuid
from datetime import UTC, datetime

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, selectinload

from app.core.errors import ConflictError, NotFoundError
from app.models import CheckoutApproval, Order, OrderItem, Payment, ProductVariant, User
from app.schemas.order import OrderItemRead, OrderRead, OrderSummary, PaymentRead, PlaceOrderRequest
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

    def history(self, user: User, limit: int = 50) -> list[OrderSummary]:
        """The customer's orders and declined attempts, newest first."""
        summaries = []
        for order in self.recent(user, limit):
            names = [item.variant_name_snapshot for item in order.items]
            title = names[0] if len(names) == 1 else f"{names[0]} and {len(names) - 1} more"
            summaries.append(OrderSummary(
                id=order.id, status=order.status, total_amount=order.total_amount, currency=order.currency,
                created_at=order.created_at, is_sandbox=order.is_sandbox,
                item_count=sum(item.quantity for item in order.items), title=title,
            ))
        return summaries

    def to_read(self, order: Order) -> OrderRead:
        payment = self.db.scalar(select(Payment).where(Payment.order_id == order.id).order_by(Payment.created_at.desc()))
        return OrderRead(
            id=order.id, status=order.status, total_amount=order.total_amount, currency=order.currency,
            created_at=order.created_at, is_sandbox=order.is_sandbox,
            items=[OrderItemRead.model_validate(i) for i in order.items],
            payment=PaymentRead.model_validate(payment) if payment else None,
        )

    def _existing(self, user: User, key: str | None, approval_id: uuid.UUID) -> Order | None:
        if key is None:
            return None
        order = self.db.scalar(select(Order).where(Order.user_id == user.id, Order.idempotency_key == key))
        if order is not None and order.approval_id != approval_id:
            raise ConflictError("This idempotency key was already used for a different order.",
                                code="idempotency_key_reused")
        return order

    def _approval(self, user: User, approval_id: uuid.UUID) -> CheckoutApproval:
        approval = self.db.scalar(
            select(CheckoutApproval).where(CheckoutApproval.id == approval_id).with_for_update()
        )
        if approval is None or approval.user_id != user.id:
            raise NotFoundError("Approval not found.")
        return approval

    @staticmethod
    def _check_usable(approval: CheckoutApproval) -> None:
        if approval.used_at is not None:
            raise ConflictError("This approval has already been used for an order.", code="approval_used")
        if approval.expires_at <= datetime.now(UTC):
            raise ConflictError("This approval has expired. Review the order and approve it again.",
                                code="approval_expired")

    def place(self, user: User, request: PlaceOrderRequest, idempotency_key: str | None = None) -> tuple[OrderRead, bool]:
        """Returns the order and whether it was replayed from an earlier request with the same key."""
        try:
            order, replayed = self._place(user, request, idempotency_key)
            self.db.commit()
        except IntegrityError:
            # Another request with the same key committed first: return its order.
            self.db.rollback()
            existing = self._existing(user, idempotency_key, request.approval_id)
            if existing is None:
                raise
            return self.to_read(existing), True
        except Exception:
            self.db.rollback()
            raise
        return self.to_read(order), replayed

    def _place(self, user: User, request: PlaceOrderRequest, key: str | None) -> tuple[Order, bool]:
        existing = self._existing(user, key, request.approval_id)
        if existing is not None:
            return existing, True
        approval = self._approval(user, request.approval_id)
        existing = self._existing(user, key, request.approval_id)  # re-check now that we hold the lock
        if existing is not None:
            return existing, True
        self._check_usable(approval)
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
            idempotency_key=key or f"sandbox-{uuid.uuid4().hex}",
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
        return order, False

    def get(self, user: User, order_id: uuid.UUID) -> OrderRead:
        order = self.db.get(Order, order_id)
        if order is None or order.user_id != user.id:
            raise NotFoundError("Order not found.")
        return self.to_read(order)
