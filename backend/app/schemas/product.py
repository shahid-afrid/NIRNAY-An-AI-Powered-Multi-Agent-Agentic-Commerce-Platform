"""Catalogue contracts. Specs are optional because unknown must stay unknown, never guessed."""

import re
import uuid
from datetime import datetime
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, computed_field, field_validator

Availability = Literal["in_stock", "limited", "out_of_stock", "unknown"]
DataStatus = Literal["complete", "incomplete", "unverified"]

# Specs a laptop decision cannot be made well without. Missing ones are reported, not filled.
KEY_SPECS = (
    "processor",
    "ram_gb",
    "storage_gb",
    "gpu",
    "display_size_in",
    "battery_wh",
    "weight_kg",
    "listed_price",
)

# Plain names for spec fields, used wherever a spec is shown to a customer.
SPEC_LABELS = {
    "processor": "Processor",
    "cpu_cores": "CPU cores",
    "ram_gb": "Memory",
    "ram_type": "Memory type",
    "ram_upgradeable": "Memory upgradeable",
    "storage_gb": "Storage",
    "storage_type": "Storage type",
    "gpu": "Graphics",
    "gpu_vram_gb": "Graphics memory",
    "display_size_in": "Screen size",
    "display_resolution": "Resolution",
    "refresh_rate_hz": "Refresh rate",
    "panel_type": "Panel",
    "battery_wh": "Battery",
    "weight_kg": "Weight",
    "operating_system": "Operating system",
    "listed_price": "Price",
}


def spec_label(field: str) -> str:
    return SPEC_LABELS.get(field, field.replace("_", " ").capitalize())


RESOLUTION = re.compile(r"^\d{3,4}x\d{3,4}$")


class VariantSpecs(BaseModel):
    processor: str | None = Field(default=None, max_length=120)
    cpu_cores: int | None = Field(default=None, ge=1, le=64)
    ram_gb: int | None = Field(default=None, ge=2, le=256)
    ram_type: str | None = Field(default=None, max_length=20)
    ram_upgradeable: bool | None = None
    storage_gb: int | None = Field(default=None, ge=32, le=16384)
    storage_type: str | None = Field(default=None, max_length=40)
    gpu: str | None = Field(default=None, max_length=120)
    gpu_vram_gb: int | None = Field(default=None, ge=1, le=64)
    display_size_in: Decimal | None = Field(default=None, ge=10, le=19)
    display_resolution: str | None = None
    refresh_rate_hz: int | None = Field(default=None, ge=30, le=500)
    panel_type: str | None = Field(default=None, max_length=20)
    battery_wh: Decimal | None = Field(default=None, ge=20, le=120)
    weight_kg: Decimal | None = Field(default=None, ge=Decimal("0.5"), le=6)
    operating_system: str | None = Field(default=None, max_length=60)

    @field_validator("display_resolution")
    @classmethod
    def resolution_format(cls, value: str | None) -> str | None:
        if value is not None and not RESOLUTION.match(value):
            raise ValueError("Resolution must look like 1920x1080")
        return value


class VariantCreate(VariantSpecs):
    sku: str = Field(min_length=3, max_length=80)
    variant_name: str = Field(min_length=3, max_length=200)
    listed_price: Decimal | None = Field(default=None, gt=0, le=1_000_000)
    merchant: str | None = Field(default=None, max_length=120)
    availability: Availability = "unknown"
    image_url: str | None = None
    data_status: DataStatus = "unverified"
    last_verified_at: datetime | None = None


class VariantRead(VariantCreate):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    product_id: uuid.UUID
    currency: str
    sandbox_stock_units: int | None = None  # test inventory of the sandbox store, not shop stock

    @computed_field
    @property
    def missing_specs(self) -> list[str]:
        return [name for name in KEY_SPECS if getattr(self, name) is None]


class ProductCreate(BaseModel):
    brand: str = Field(min_length=1, max_length=60)
    family: str = Field(min_length=1, max_length=120)
    model: str = Field(min_length=1, max_length=120)
    description: str | None = None
    variants: list[VariantCreate] = Field(default_factory=list)


class ProductRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    category: str
    brand: str
    family: str
    model: str
    description: str | None
    variants: list[VariantRead]


class VariantWithProduct(VariantRead):
    brand: str
    family: str
    model: str


class VariantFilters(BaseModel):
    brand: str | None = None
    min_price: Decimal | None = Field(default=None, ge=0)
    max_price: Decimal | None = Field(default=None, gt=0)
    min_ram_gb: int | None = Field(default=None, ge=2)
    min_storage_gb: int | None = Field(default=None, ge=32)
    dedicated_gpu: bool | None = None
    max_weight_kg: Decimal | None = Field(default=None, gt=0)
    availability: Availability | None = None
    sort: Literal["price_asc", "price_desc", "ram_desc", "newest"] = "price_asc"
    page: int = Field(default=1, ge=1)
    page_size: int = Field(default=20, ge=1, le=100)


class VariantPage(BaseModel):
    items: list[VariantWithProduct]
    total: int
    page: int
    page_size: int
