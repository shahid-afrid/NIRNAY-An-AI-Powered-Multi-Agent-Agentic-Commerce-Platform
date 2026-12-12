"""Load the curated laptop catalogue (laptops.json) with its evidence.

Run from backend/:  python -m app.seed.load_catalogue
Safe to run again: existing products and SKUs are skipped, nothing is overwritten.
"""

import json
import logging
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from pathlib import Path

from sqlalchemy.orm import Session

from app.db.session import SessionLocal
from app.db.transaction import transaction
from app.models import Product, ProductEvidence, ProductPrice, ProductVariant
from app.repositories.product_repository import ProductRepository, VariantRepository
from app.schemas.product import KEY_SPECS, VariantCreate

logger = logging.getLogger(__name__)

DATA_FILE = Path(__file__).with_name("laptops.json")
PRICE_FRESH_FOR = timedelta(days=30)

SANDBOX_STOCK_UNITS = 5


def _ts(value: str) -> datetime:
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


def _evidence(claim, value, source, status, notes=None) -> ProductEvidence:
    return ProductEvidence(
        claim=claim,
        claim_value=str(value),
        source_name=source["name"],
        source_url=source.get("url"),
        retrieved_at=_ts(source["retrieved_at"]),
        status=status,
        notes=notes,
    )


def build_variant(raw: dict, sources: dict, now: datetime) -> ProductVariant:
    specs = {name: entry[0] for name, entry in raw["specs"].items()}
    evidence = []
    for name, entry in raw["specs"].items():
        value, source_key, status, *notes = entry
        evidence.append(_evidence(name, value, sources[source_key], status, notes[0] if notes else None))
    for conflict in raw.get("conflicts", []):
        evidence.append(
            _evidence(conflict["claim"], conflict["value"], sources[conflict["source"]], "conflicting", conflict["note"])
        )
        for item in evidence:
            if item.claim == conflict["claim"] and item.status == "verified":
                item.notes = (item.notes + " " if item.notes else "") + "Another source disagrees."
    for claim, note in raw.get("missing_notes", {}).items():
        evidence.append(
            ProductEvidence(
                claim=claim, claim_value="not confirmed", source_name="NIRNAY catalogue review",
                source_url=None, retrieved_at=now, status="unverified", notes=note,
            )
        )

    prices = [
        ProductPrice(
            merchant=p["merchant"], amount=Decimal(str(p["amount"])), observed_at=_ts(p["observed_at"]),
            source_url=sources[p["source"]].get("url"),
        )
        for p in raw.get("prices", [])
    ]
    latest = max(prices, key=lambda p: p.observed_at, default=None)
    if latest is not None:
        status = "verified" if now - latest.observed_at <= PRICE_FRESH_FOR else "outdated"
        evidence.append(
            _evidence("listed_price", latest.amount, sources[raw["prices"][prices.index(latest)]["source"]], status,
                      f"Observed {latest.observed_at.date().isoformat()} at {latest.merchant}.")
        )

    # Validates ranges and formats before anything reaches the database.
    validated = VariantCreate(
        sku=raw["sku"],
        variant_name=raw["variant_name"],
        listed_price=latest.amount if latest else None,
        merchant=latest.merchant if latest else None,
        **specs,
    )
    statuses = {e.status for e in evidence}
    missing = [k for k in KEY_SPECS if getattr(validated, k) is None]
    if statuses <= {"unverified"}:
        data_status = "unverified"
    elif missing or "conflicting" in statuses:
        data_status = "incomplete"
    else:
        data_status = "complete"

    variant = ProductVariant(
        **validated.model_dump(exclude={"data_status", "last_verified_at", "availability"}),
        availability="unknown",
        # Stock of the sandbox store only, so the sandbox checkout can be tried. Not real shop stock.
        sandbox_stock_units=SANDBOX_STOCK_UNITS,
        data_status=data_status,
        last_verified_at=max(e.retrieved_at for e in evidence),
    )
    variant.evidence = evidence
    variant.prices = prices
    return variant


def load(db: Session, data: dict | None = None, now: datetime | None = None) -> dict:
    data = data or json.loads(DATA_FILE.read_text(encoding="utf-8"))
    now = now or datetime.now(UTC)
    products, variants = ProductRepository(db), VariantRepository(db)
    created = {"products": 0, "variants": 0, "skipped": 0}
    with transaction(db):
        for raw_product in data["products"]:
            product = products.find(raw_product["brand"], raw_product["family"], raw_product["model"])
            if product is None:
                product = Product(brand=raw_product["brand"], family=raw_product["family"], model=raw_product["model"])
                products.add(product)
                created["products"] += 1
            for raw_variant in raw_product["variants"]:
                if variants.sku_exists(raw_variant["sku"]):
                    created["skipped"] += 1
                    continue
                variant = build_variant(raw_variant, data["sources"], now)
                variant.product_id = product.id
                variants.add(variant)
                created["variants"] += 1
    return created


def main() -> None:
    logging.basicConfig(level=logging.INFO)
    with SessionLocal() as db:
        result = load(db)
    logger.info("Catalogue loaded: %s", result)


if __name__ == "__main__":
    main()
