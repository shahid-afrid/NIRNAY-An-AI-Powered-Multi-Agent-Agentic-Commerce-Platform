from datetime import UTC, datetime, timedelta

import pytest

from app.core.config import get_settings
from app.models import Product, ProductEvidence, ProductVariant
from app.services.evidence_service import EvidenceService

NOW = datetime(2026, 12, 11, tzinfo=UTC)


def make_variant(db, **specs):
    variant = ProductVariant(product=Product(brand="T", family="F", model="M"), sku="EV-1", variant_name="v", **specs)
    db.add(variant)
    db.commit()
    return variant


def record(variant, claim, value, status="verified", age_days=1, source="Maker spec page"):
    return ProductEvidence(
        variant=variant, claim=claim, claim_value=str(value), source_name=source,
        source_url="https://example.org/spec", retrieved_at=NOW - timedelta(days=age_days), status=status,
    )


def claim(ledger, name):
    return next(c for c in ledger.claims if c.claim == name)


def test_disagreeing_sources_make_a_claim_conflicting(db):
    variant = make_variant(db, ram_gb=16)
    db.add_all([record(variant, "ram_gb", 16), record(variant, "ram_gb", 8, source="Retail listing")])
    db.commit()
    ram = claim(EvidenceService(db).ledger(variant.id, now=NOW), "ram_gb")
    assert ram.status == "conflicting"
    assert ram.values == ["16", "8"]


def test_old_price_is_outdated_but_old_spec_is_not(db):
    variant = make_variant(db, ram_gb=16)
    db.add_all([record(variant, "listed_price", 50000, age_days=45), record(variant, "ram_gb", 16, age_days=45)])
    db.commit()
    ledger = EvidenceService(db).ledger(variant.id, now=NOW)
    assert claim(ledger, "listed_price").status == "outdated"
    assert claim(ledger, "ram_gb").status == "verified"


def test_claim_takes_weakest_status(db):
    variant = make_variant(db, gpu="RTX 4050")
    db.add_all([record(variant, "gpu", "RTX 4050"), record(variant, "gpu", "RTX 4050", status="unverified")])
    db.commit()
    assert claim(EvidenceService(db).ledger(variant.id, now=NOW), "gpu").status == "unverified"


def test_missing_specs_include_values_without_evidence(db):
    variant = make_variant(db, ram_gb=16, processor="Ryzen 5")
    db.add(record(variant, "ram_gb", 16))
    db.commit()
    missing = EvidenceService(db).ledger(variant.id, now=NOW).missing
    assert "processor" in missing  # has a value but no evidence, so it is not trusted
    assert "ram_gb" not in missing


@pytest.fixture()
def admin(monkeypatch):
    monkeypatch.setattr(get_settings(), "catalogue_admin_key", "k-123456")
    return {"X-Admin-Key": "k-123456"}


def test_evidence_api_round_trip(client, db, admin):
    variant = make_variant(db, ram_gb=16)
    payload = {
        "claim": "ram_gb", "claim_value": "16", "source_name": "Maker spec page",
        "retrieved_at": datetime.now(UTC).isoformat(), "status": "verified",
    }
    assert client.post(f"/api/v1/catalogue/variants/{variant.id}/evidence", json=payload).status_code == 403
    created = client.post(f"/api/v1/catalogue/variants/{variant.id}/evidence", json=payload, headers=admin)
    assert created.status_code == 201 and created.json()["source_url"] is None
    ledger = client.get(f"/api/v1/catalogue/variants/{variant.id}/evidence").json()
    assert ledger["status_counts"]["verified"] == 1


def test_invalid_status_and_url_are_rejected(client, db, admin):
    variant = make_variant(db)
    base = {"claim": "ram_gb", "claim_value": "16", "source_name": "x" * 3, "retrieved_at": NOW.isoformat()}
    url = f"/api/v1/catalogue/variants/{variant.id}/evidence"
    assert client.post(url, json={**base, "status": "probably"}, headers=admin).status_code == 422
    assert client.post(url, json={**base, "source_url": "not a url"}, headers=admin).status_code == 422
