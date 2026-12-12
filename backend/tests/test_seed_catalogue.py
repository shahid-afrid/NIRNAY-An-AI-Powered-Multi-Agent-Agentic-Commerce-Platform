from datetime import UTC, datetime

from app.models import ProductEvidence, ProductVariant
from app.seed.load_catalogue import load

NOW = datetime(2026, 12, 11, 18, 0, tzinfo=UTC)


def test_seed_loads_every_variant_with_evidence(db):
    result = load(db, now=NOW)
    assert result["variants"] == db.query(ProductVariant).count() == 5
    for variant in db.query(ProductVariant).all():
        claims = {e.claim for e in variant.evidence}
        for field in ("processor", "ram_gb", "storage_gb", "gpu", "display_size_in"):
            if getattr(variant, field) is not None:
                assert field in claims, f"{variant.sku} has {field} without evidence"


def test_seed_is_idempotent(db):
    load(db, now=NOW)
    again = load(db, now=NOW)
    assert again == {"products": 0, "variants": 0, "skipped": 5}


def test_old_prices_are_marked_outdated_and_unknown_prices_stay_empty(db):
    load(db, now=NOW)
    mba = db.query(ProductVariant).filter_by(sku="APPLE-MBA13-M4-8GPU-16-256").one()
    price_evidence = [e for e in mba.evidence if e.claim == "listed_price"]
    assert price_evidence[0].status == "outdated"
    no_price = db.query(ProductVariant).filter_by(sku="APPLE-MBA13-M4-10GPU-16-512").one()
    assert no_price.listed_price is None and no_price.prices == []


def test_conflicts_and_gaps_are_recorded(db):
    load(db, now=NOW)
    lenovo = db.query(ProductVariant).filter_by(sku="LENOVO-IPS5-14IMH9-U5-16-512").one()
    assert lenovo.battery_wh is None
    assert lenovo.data_status == "incomplete"
    assert any(e.claim == "storage_type" and e.status == "conflicting" for e in lenovo.evidence)
    assert any(e.claim == "battery_wh" and "47Wh or 57Wh" in (e.notes or "") for e in lenovo.evidence)


def test_no_source_url_is_invented(db):
    load(db, now=NOW)
    urls = {e.source_url for e in db.query(ProductEvidence).all()}
    assert None in urls  # review notes have no URL
    assert all(u is None or u.startswith("https://") for u in urls)
