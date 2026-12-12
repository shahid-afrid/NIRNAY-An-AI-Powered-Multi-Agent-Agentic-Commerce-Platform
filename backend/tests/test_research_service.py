from datetime import UTC, datetime
from decimal import Decimal

from app.agents.schemas import IntentExtraction
from app.models import Product, ProductEvidence, ProductVariant
from app.services.research_service import ResearchService

NOW = datetime(2026, 12, 11, tzinfo=UTC)


def add(db, brand, sku, price=None, ram=16, gpu="Intel Iris Xe Graphics", **extra):
    product = db.query(Product).filter_by(brand=brand).one_or_none() or Product(brand=brand, family="F", model=brand)
    v = ProductVariant(product=product, sku=sku, variant_name=sku, ram_gb=ram, gpu=gpu,
                       listed_price=Decimal(price) if price else None, **extra)
    db.add(v)
    db.commit()
    return v


def skus(result):
    return [c.variant.sku for c in result.candidates]


def test_budget_keeps_stretch_and_unknown_price_but_flags_them(db):
    add(db, "A", "cheap", 60000)
    add(db, "A", "stretch", 75000)
    add(db, "A", "pricey", 90000)
    add(db, "A", "unknown")
    result = ResearchService(db).research(IntentExtraction(budget_max_inr=70000), now=NOW)
    fits = {c.variant.sku: c.price_fit for c in result.candidates}
    assert fits == {"cheap": "within_budget", "stretch": "over_budget_stretch", "unknown": "price_unknown"}
    assert result.excluded == {"over_budget": 1}
    assert skus(result)[0] == "cheap"
    assert any("no checked price" in n for n in result.notes)


def test_hard_requirements_exclude(db):
    add(db, "Apple", "mac", 99900, gpu="Apple M4 integrated 8-core GPU")
    add(db, "HP", "gamer", 79490, gpu="NVIDIA GeForce RTX 4050 Laptop GPU")
    add(db, "Lenovo", "thin", 65000, ram=8)
    req = IntentExtraction(needs_dedicated_gpu=True, operating_system="windows", min_ram_gb=16)
    result = ResearchService(db).research(req, now=NOW)
    assert skus(result) == ["gamer"]
    assert result.excluded == {"operating_system": 1, "too_little_ram": 1}


def test_missing_data_never_excludes(db):
    add(db, "X", "mystery", 50000, ram=None, gpu=None)
    req = IntentExtraction(min_ram_gb=16, needs_dedicated_gpu=True, budget_max_inr=60000)
    result = ResearchService(db).research(req, now=NOW)
    assert skus(result) == ["mystery"]
    assert "ram_gb" in result.candidates[0].missing and "gpu" in result.candidates[0].missing


def test_evidence_conflicts_and_outdated_claims_are_reported(db):
    v = add(db, "Y", "noted", 50000)
    db.add_all([
        ProductEvidence(variant=v, claim="ram_gb", claim_value="16", source_name="maker", retrieved_at=NOW, status="verified"),
        ProductEvidence(variant=v, claim="ram_gb", claim_value="8", source_name="shop", retrieved_at=NOW, status="verified"),
        ProductEvidence(variant=v, claim="listed_price", claim_value="50000", source_name="shop",
                        retrieved_at=datetime(2026, 1, 1, tzinfo=UTC), status="verified"),
    ])
    db.commit()
    candidate = ResearchService(db).research(IntentExtraction(), now=NOW).candidates[0]
    assert candidate.conflicts == ["ram_gb"]
    assert candidate.outdated == ["listed_price"]


def test_empty_catalogue_is_explained(db):
    result = ResearchService(db).research(IntentExtraction(budget_max_inr=50000), now=NOW)
    assert result.candidates == [] and result.notes == ["The catalogue is empty."]
