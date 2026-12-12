import uuid

from sqlalchemy import CheckConstraint, ForeignKey, String
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, TimestampMixin, UUIDPrimaryKeyMixin

VERDICTS = ("BUY", "WAIT", "ALTERNATIVE", "AVOID")


class DecisionReceipt(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """A stored recommendation. The full structured receipt lives in `content`."""

    __tablename__ = "decision_receipts"
    __table_args__ = (
        CheckConstraint("verdict IN ('BUY','WAIT','ALTERNATIVE','AVOID')", name="verdict_valid"),
    )

    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    session_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("shopping_sessions.id", ondelete="SET NULL"), index=True
    )
    variant_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("product_variants.id", ondelete="SET NULL")
    )
    verdict: Mapped[str] = mapped_column(String(12))
    content: Mapped[dict] = mapped_column(JSONB)
