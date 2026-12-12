import uuid
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, HttpUrl

EvidenceStatus = Literal["verified", "partially_verified", "conflicting", "unverified", "outdated"]


class EvidenceCreate(BaseModel):
    claim: str = Field(min_length=2, max_length=80)
    claim_value: str = Field(min_length=1, max_length=500)
    source_name: str = Field(min_length=2, max_length=200)
    source_url: HttpUrl | None = None  # left empty when there is no URL; never invented
    retrieved_at: datetime
    status: EvidenceStatus = "unverified"
    notes: str | None = Field(default=None, max_length=1000)


class EvidenceRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    claim: str
    claim_value: str
    source_name: str
    source_url: str | None
    retrieved_at: datetime
    status: EvidenceStatus
    notes: str | None


class ClaimSummary(BaseModel):
    claim: str
    status: EvidenceStatus
    values: list[str]
    records: list[EvidenceRead]


class EvidenceLedger(BaseModel):
    variant_id: uuid.UUID
    claims: list[ClaimSummary]
    missing: list[str]
    status_counts: dict[str, int]
