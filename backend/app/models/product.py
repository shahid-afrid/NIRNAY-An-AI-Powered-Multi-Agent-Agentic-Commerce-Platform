import uuid
from datetime import datetime
from decimal import Decimal

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    Numeric,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin, UUIDPrimaryKeyMixin


class Product(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """A model family, e.g. Lenovo IdeaPad Slim 5. Exact configurations are variants."""

    __tablename__ = "products"
    __table_args__ = (UniqueConstraint("brand", "family", "model", name="uq_products_brand_family_model"),)

    category: Mapped[str] = mapped_column(String(40), default="laptop", server_default="laptop")
    brand: Mapped[str] = mapped_column(String(60), index=True)
    family: Mapped[str] = mapped_column(String(120))
    model: Mapped[str] = mapped_column(String(120))
    description: Mapped[str | None] = mapped_column(Text)

    variants: Mapped[list["ProductVariant"]] = relationship(
        back_populates="product", cascade="all, delete-orphan"
    )


class ProductVariant(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """One exact, purchasable configuration. Specs are filled out further in commit 13."""

    __tablename__ = "product_variants"
    __table_args__ = (
        CheckConstraint("listed_price IS NULL OR listed_price > 0", name="listed_price_positive"),
    )

    product_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("products.id", ondelete="CASCADE"), index=True)
    sku: Mapped[str] = mapped_column(String(80), unique=True)
    variant_name: Mapped[str] = mapped_column(String(200))
    listed_price: Mapped[Decimal | None] = mapped_column(Numeric(12, 2))
    currency: Mapped[str] = mapped_column(String(3), default="INR", server_default="INR")
    last_verified_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    product: Mapped[Product] = relationship(back_populates="variants")
    evidence: Mapped[list["ProductEvidence"]] = relationship(
        back_populates="variant", cascade="all, delete-orphan"
    )


EVIDENCE_STATUSES = ("verified", "partially_verified", "conflicting", "unverified", "outdated")


class ProductEvidence(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """One claim about one exact variant, with where it came from and how much to trust it."""

    __tablename__ = "product_evidence"
    __table_args__ = (
        CheckConstraint(
            "status IN ('verified','partially_verified','conflicting','unverified','outdated')",
            name="status_valid",
        ),
    )

    variant_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("product_variants.id", ondelete="CASCADE"), index=True
    )
    claim: Mapped[str] = mapped_column(String(80))  # e.g. "ram_gb", "processor"
    claim_value: Mapped[str] = mapped_column(Text)
    source_name: Mapped[str] = mapped_column(String(200))
    source_url: Mapped[str | None] = mapped_column(Text)  # never invented; null when unavailable
    retrieved_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    status: Mapped[str] = mapped_column(String(20), default="unverified", server_default="unverified")
    notes: Mapped[str | None] = mapped_column(Text)

    variant: Mapped[ProductVariant] = relationship(back_populates="evidence")
