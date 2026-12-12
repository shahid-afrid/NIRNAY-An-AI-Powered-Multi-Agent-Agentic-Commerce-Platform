import secrets
import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Header, Query, status
from pydantic import BaseModel, Field

from app.api.deps import DbSession
from app.core.config import get_settings
from app.core.errors import ForbiddenError
from app.schemas.product import (
    ProductCreate,
    ProductRead,
    VariantCreate,
    VariantFilters,
    VariantPage,
    VariantRead,
    VariantWithProduct,
)
from app.schemas.evidence import EvidenceCreate, EvidenceLedger, EvidenceRead
from app.services.catalogue_service import CatalogueService
from app.services.evidence_service import EvidenceService

router = APIRouter(prefix="/catalogue", tags=["catalogue"])


def require_admin_key(x_admin_key: Annotated[str | None, Header()] = None) -> None:
    expected = get_settings().catalogue_admin_key
    if not expected or not x_admin_key or not secrets.compare_digest(x_admin_key, expected):
        raise ForbiddenError("Catalogue changes need an administrator key.", code="admin_key_required")


AdminOnly = Depends(require_admin_key)


@router.get("/variants", response_model=VariantPage)
def search_variants(db: DbSession, filters: Annotated[VariantFilters, Query()]):
    return CatalogueService(db).search(filters)


@router.get("/variants/{variant_id}", response_model=VariantWithProduct)
def get_variant(variant_id: uuid.UUID, db: DbSession):
    return CatalogueService(db).get_variant(variant_id)


@router.get("/products/{product_id}", response_model=ProductRead)
def get_product(product_id: uuid.UUID, db: DbSession):
    return CatalogueService(db).get_product(product_id)


@router.post("/products", response_model=ProductRead, status_code=status.HTTP_201_CREATED, dependencies=[AdminOnly])
def create_product(payload: ProductCreate, db: DbSession):
    return CatalogueService(db).create_product(payload)


@router.post(
    "/products/{product_id}/variants",
    response_model=VariantRead,
    status_code=status.HTTP_201_CREATED,
    dependencies=[AdminOnly],
)
def add_variant(product_id: uuid.UUID, payload: VariantCreate, db: DbSession):
    return CatalogueService(db).add_variant(product_id, payload)


@router.get("/variants/{variant_id}/evidence", response_model=EvidenceLedger)
def get_evidence(variant_id: uuid.UUID, db: DbSession):
    return EvidenceService(db).ledger(variant_id)


@router.post(
    "/variants/{variant_id}/evidence",
    response_model=EvidenceRead,
    status_code=status.HTTP_201_CREATED,
    dependencies=[AdminOnly],
)
def add_evidence(variant_id: uuid.UUID, payload: EvidenceCreate, db: DbSession):
    return EvidenceService(db).add(variant_id, payload)


class SandboxStock(BaseModel):
    units: int = Field(ge=0, le=1000)


@router.put("/variants/{variant_id}/sandbox-stock", response_model=VariantRead, dependencies=[AdminOnly])
def set_sandbox_stock(variant_id: uuid.UUID, payload: SandboxStock, db: DbSession):
    """Set how many units the sandbox store holds. This is test inventory, not real shop stock."""
    return CatalogueService(db).set_sandbox_stock(variant_id, payload.units)
