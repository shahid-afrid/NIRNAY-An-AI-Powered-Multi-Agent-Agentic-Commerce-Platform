import uuid
from datetime import datetime
from decimal import Decimal

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Integer,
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


AVAILABILITY_STATES = ("in_stock", "limited", "out_of_stock", "unknown")
DATA_STATUSES = ("complete", "incomplete", "unverified")


class ProductVariant(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """One exact, purchasable configuration. Every spec is nullable: unknown stays unknown."""

    __tablename__ = "product_variants"
    __table_args__ = (
        CheckConstraint("listed_price IS NULL OR listed_price > 0", name="listed_price_positive"),
        CheckConstraint("ram_gb IS NULL OR ram_gb BETWEEN 2 AND 256", name="ram_range"),
        CheckConstraint("storage_gb IS NULL OR storage_gb BETWEEN 32 AND 16384", name="storage_range"),
        CheckConstraint("gpu_vram_gb IS NULL OR gpu_vram_gb BETWEEN 1 AND 64", name="vram_range"),
        CheckConstraint("display_size_in IS NULL OR display_size_in BETWEEN 10 AND 19", name="display_range"),
        CheckConstraint("refresh_rate_hz IS NULL OR refresh_rate_hz BETWEEN 30 AND 500", name="refresh_range"),
        CheckConstraint("battery_wh IS NULL OR battery_wh BETWEEN 20 AND 120", name="battery_range"),
        CheckConstraint("weight_kg IS NULL OR weight_kg BETWEEN 0.5 AND 6", name="weight_range"),
        CheckConstraint(
            "availability IN ('in_stock','limited','out_of_stock','unknown')", name="availability_valid"
        ),
        CheckConstraint("data_status IN ('complete','incomplete','unverified')", name="data_status_valid"),
        CheckConstraint(
            "sandbox_stock_units IS NULL OR sandbox_stock_units >= 0", name="sandbox_stock_non_negative"
        ),
    )

    product_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("products.id", ondelete="CASCADE"), index=True)
    sku: Mapped[str] = mapped_column(String(80), unique=True)
    variant_name: Mapped[str] = mapped_column(String(200))

    processor: Mapped[str | None] = mapped_column(String(120))
    cpu_cores: Mapped[int | None] = mapped_column(Integer)
    ram_gb: Mapped[int | None] = mapped_column(Integer, index=True)
    ram_type: Mapped[str | None] = mapped_column(String(20))
    ram_upgradeable: Mapped[bool | None] = mapped_column(Boolean)
    storage_gb: Mapped[int | None] = mapped_column(Integer)
    storage_type: Mapped[str | None] = mapped_column(String(40))
    gpu: Mapped[str | None] = mapped_column(String(120))
    gpu_vram_gb: Mapped[int | None] = mapped_column(Integer)
    display_size_in: Mapped[Decimal | None] = mapped_column(Numeric(4, 1))
    display_resolution: Mapped[str | None] = mapped_column(String(20))
    refresh_rate_hz: Mapped[int | None] = mapped_column(Integer)
    panel_type: Mapped[str | None] = mapped_column(String(20))
    battery_wh: Mapped[Decimal | None] = mapped_column(Numeric(5, 1))
    weight_kg: Mapped[Decimal | None] = mapped_column(Numeric(4, 2))
    operating_system: Mapped[str | None] = mapped_column(String(60))

    listed_price: Mapped[Decimal | None] = mapped_column(Numeric(12, 2), index=True)
    currency: Mapped[str] = mapped_column(String(3), default="INR", server_default="INR")
    merchant: Mapped[str | None] = mapped_column(String(120))
    availability: Mapped[str] = mapped_column(String(20), default="unknown", server_default="unknown")
    # Units the NIRNAY sandbox store can sell. Not real shop stock; None means not sold here.
    sandbox_stock_units: Mapped[int | None] = mapped_column(Integer)
    image_url: Mapped[str | None] = mapped_column(Text)
    data_status: Mapped[str] = mapped_column(String(20), default="unverified", server_default="unverified")
    last_verified_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    product: Mapped[Product] = relationship(back_populates="variants")
    evidence: Mapped[list["ProductEvidence"]] = relationship(
        back_populates="variant", cascade="all, delete-orphan"
    )
    prices: Mapped[list["ProductPrice"]] = relationship(
        back_populates="variant", cascade="all, delete-orphan", order_by="ProductPrice.observed_at.desc()"
    )


class ProductPrice(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """A price seen at a merchant at a moment. History is kept; nothing is overwritten."""

    __tablename__ = "product_prices"
    __table_args__ = (CheckConstraint("amount > 0", name="amount_positive"),)

    variant_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("product_variants.id", ondelete="CASCADE"), index=True
    )
    merchant: Mapped[str] = mapped_column(String(120))
    amount: Mapped[Decimal] = mapped_column(Numeric(12, 2))
    currency: Mapped[str] = mapped_column(String(3), default="INR", server_default="INR")
    observed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    source_url: Mapped[str | None] = mapped_column(Text)

    variant: Mapped[ProductVariant] = relationship(back_populates="prices")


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
