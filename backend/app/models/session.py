import uuid
from datetime import datetime

from sqlalchemy import Boolean, CheckConstraint, DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin, UUIDPrimaryKeyMixin


class ShoppingSession(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """One customer conversation with the assistant, from first message to decision."""

    __tablename__ = "shopping_sessions"

    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    status: Mapped[str] = mapped_column(String(30), default="collecting", server_default="collecting")

    requirements: Mapped[list["CustomerRequirement"]] = relationship(
        back_populates="session", cascade="all, delete-orphan", order_by="CustomerRequirement.created_at"
    )


class CustomerRequirement(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """A validated snapshot of what the customer needs, after each message or correction."""

    __tablename__ = "customer_requirements"

    session_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("shopping_sessions.id", ondelete="CASCADE"), index=True
    )
    source: Mapped[str] = mapped_column(String(20))  # "intent_agent" or "customer_edit"
    raw_message: Mapped[str | None] = mapped_column(Text)
    requirements: Mapped[dict] = mapped_column(JSONB)
    follow_up_questions: Mapped[list] = mapped_column(JSONB, default=list)
    is_complete: Mapped[bool] = mapped_column(Boolean, default=False)
    prompt_version: Mapped[str | None] = mapped_column(String(40))

    session: Mapped[ShoppingSession] = relationship(back_populates="requirements")


class ProductComparison(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """A saved, deterministic comparison of exact variants against a session's requirements."""

    __tablename__ = "product_comparisons"

    session_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("shopping_sessions.id", ondelete="CASCADE"), index=True
    )
    variant_ids: Mapped[list] = mapped_column(JSONB)
    result: Mapped[dict] = mapped_column(JSONB)


class AgentExecutionLog(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """One agent step of one journey run, kept so a customer (and we) can see what ran and why."""

    __tablename__ = "agent_execution_logs"
    __table_args__ = (
        CheckConstraint("status IN ('completed','failed','skipped')", name="status_valid"),
        CheckConstraint("duration_ms >= 0", name="duration_non_negative"),
    )

    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    session_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("shopping_sessions.id", ondelete="CASCADE"), index=True
    )
    run_id: Mapped[uuid.UUID] = mapped_column(index=True)
    agent: Mapped[str] = mapped_column(String(20))
    status: Mapped[str] = mapped_column(String(12))
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    duration_ms: Mapped[int] = mapped_column(Integer)
    detail: Mapped[str] = mapped_column(String(300), default="")
    error_code: Mapped[str | None] = mapped_column(String(50))
