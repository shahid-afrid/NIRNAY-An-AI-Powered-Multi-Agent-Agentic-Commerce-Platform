import uuid
from datetime import datetime
from decimal import Decimal

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    Integer,
    Numeric,
    String,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin, UUIDPrimaryKeyMixin


class Cart(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "carts"

    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), unique=True)

    items: Mapped[list["CartItem"]] = relationship(back_populates="cart", cascade="all, delete-orphan")


class CartItem(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "cart_items"
    __table_args__ = (
        UniqueConstraint("cart_id", "variant_id", name="uq_cart_items_cart_variant"),
        CheckConstraint("quantity > 0", name="quantity_positive"),
    )

    cart_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("carts.id", ondelete="CASCADE"), index=True)
    variant_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("product_variants.id", ondelete="RESTRICT"))
    quantity: Mapped[int] = mapped_column(Integer, default=1)
    # Price when added, so checkout can show any change since. Unknown prices stay unknown.
    price_at_add: Mapped[Decimal | None] = mapped_column(Numeric(12, 2))
    # The decision that led here, if any.
    receipt_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("decision_receipts.id", ondelete="SET NULL")
    )

    cart: Mapped[Cart] = relationship(back_populates="items")


ORDER_STATUSES = ("pending", "confirmed", "failed", "cancelled")


class Order(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "orders"
    __table_args__ = (
        UniqueConstraint("user_id", "idempotency_key", name="uq_orders_user_idempotency"),
        CheckConstraint("status IN ('pending','confirmed','failed','cancelled')", name="status_valid"),
        CheckConstraint("total_amount >= 0", name="total_non_negative"),
    )

    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"), index=True)
    idempotency_key: Mapped[str] = mapped_column(String(80))
    status: Mapped[str] = mapped_column(String(20), default="pending", server_default="pending")
    total_amount: Mapped[Decimal] = mapped_column(Numeric(12, 2))
    currency: Mapped[str] = mapped_column(String(3), default="INR", server_default="INR")
    is_sandbox: Mapped[bool] = mapped_column(default=True, server_default="true")
    approval_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("checkout_approvals.id", ondelete="SET NULL")
    )

    items: Mapped[list["OrderItem"]] = relationship(back_populates="order", cascade="all, delete-orphan")


class OrderItem(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "order_items"
    __table_args__ = (
        CheckConstraint("quantity > 0", name="quantity_positive"),
        CheckConstraint("unit_price > 0", name="unit_price_positive"),
    )

    order_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("orders.id", ondelete="CASCADE"), index=True)
    variant_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("product_variants.id", ondelete="RESTRICT"))
    # Snapshot so later catalogue changes never rewrite what the customer agreed to.
    variant_name_snapshot: Mapped[str] = mapped_column(String(200))
    unit_price: Mapped[Decimal] = mapped_column(Numeric(12, 2))
    quantity: Mapped[int] = mapped_column(Integer)

    order: Mapped[Order] = relationship(back_populates="items")


class CheckoutApproval(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """The customer's explicit approval of one exact checkout summary. Nothing is ordered or paid
    without one, it expires, and it can be used once."""

    __tablename__ = "checkout_approvals"
    __table_args__ = (CheckConstraint("total_amount >= 0", name="total_non_negative"),)

    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    fingerprint: Mapped[str] = mapped_column(String(64))
    total_amount: Mapped[Decimal] = mapped_column(Numeric(12, 2))
    acknowledged_changes: Mapped[bool] = mapped_column(default=False)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    used_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


PAYMENT_STATUSES = ("succeeded", "failed")


class Payment(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """A sandbox payment attempt. No card number, CVV, UPI id or bank detail is ever stored or
    even received: the sandbox provider needs none."""

    __tablename__ = "payments"
    __table_args__ = (
        CheckConstraint("status IN ('succeeded','failed')", name="status_valid"),
        CheckConstraint("provider = 'sandbox'", name="sandbox_only"),
        CheckConstraint("amount >= 0", name="amount_non_negative"),
    )

    order_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("orders.id", ondelete="CASCADE"), index=True)
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    provider: Mapped[str] = mapped_column(String(20), default="sandbox")
    status: Mapped[str] = mapped_column(String(12))
    amount: Mapped[Decimal] = mapped_column(Numeric(12, 2))
    currency: Mapped[str] = mapped_column(String(3), default="INR")
    reference: Mapped[str] = mapped_column(String(40), unique=True)
    failure_reason: Mapped[str | None] = mapped_column(String(200))
