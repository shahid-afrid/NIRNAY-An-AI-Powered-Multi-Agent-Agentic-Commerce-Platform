"""Shopping Agent: cart operations plus an honest read of the price.

Prices differ between shops and "discounts" are often measured against an inflated list price.
The agent compares only prices NIRNAY actually observed: the lowest recent offer, and how it
stands against the lowest price seen over the last 90 days. With too little history it says so.
"""

import uuid
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.models import ProductPrice, ProductVariant, User
from app.schemas.cart import CartView
from app.services.cart_service import CartService

FRESH_OFFER = timedelta(days=30)
HISTORY_WINDOW = timedelta(days=90)
MIN_HISTORY = 3
NEAR_LOW = Decimal("1.02")  # within 2% of the recent low counts as a good price

DealStatus = Literal["good_price", "above_recent_low", "not_enough_history", "no_recent_offer"]


class Offer(BaseModel):
    merchant: str
    amount: Decimal
    observed_at: datetime
    source_url: str | None


class PriceInsight(BaseModel):
    variant_id: uuid.UUID
    offers: list[Offer]
    best_offer: Offer | None
    recent_low: Decimal | None
    observations: int
    status: DealStatus
    note: str


def _rupees(amount: Decimal) -> str:
    return f"₹{amount:,.0f}"


def price_insight(variant_id: uuid.UUID, prices: list[ProductPrice], now: datetime | None = None) -> PriceInsight:
    now = now or datetime.now(UTC)
    latest: dict[str, ProductPrice] = {}
    for p in sorted(prices, key=lambda p: p.observed_at):
        latest[p.merchant] = p
    offers = sorted(
        (Offer(merchant=p.merchant, amount=p.amount, observed_at=p.observed_at, source_url=p.source_url)
         for p in latest.values() if now - p.observed_at <= FRESH_OFFER),
        key=lambda o: o.amount,
    )
    history = [p.amount for p in prices if now - p.observed_at <= HISTORY_WINDOW]
    best = offers[0] if offers else None
    low = min(history) if history else None

    def result(status: DealStatus, note: str) -> PriceInsight:
        return PriceInsight(variant_id=variant_id, offers=offers, best_offer=best, recent_low=low,
                            observations=len(history), status=status, note=note)

    if best is None:
        return result("no_recent_offer", "No shop price seen in the last 30 days. Check the price before buying.")
    if len(history) < MIN_HISTORY:
        return result("not_enough_history",
                      f"Lowest recent offer {_rupees(best.amount)} at {best.merchant}. Too few prices on record "
                      "to say whether it is a good deal.")
    if best.amount <= low * NEAR_LOW:
        return result("good_price",
                      f"{_rupees(best.amount)} at {best.merchant} is at or near the lowest price seen in 90 days.")
    return result("above_recent_low",
                  f"{_rupees(best.amount)} at {best.merchant} is {_rupees(best.amount - low)} more than the lowest "
                  f"price seen in 90 days ({_rupees(low)}). A sale price may not be the bargain it looks.")


@dataclass
class ShoppingAgent:
    db: Session

    @property
    def carts(self) -> CartService:
        return CartService(self.db)

    def insight(self, variant_id: uuid.UUID) -> PriceInsight:
        variant = self.db.get(ProductVariant, variant_id)
        return price_insight(variant.id, list(variant.prices))

    def add(self, user: User, variant_id: uuid.UUID, receipt_id: uuid.UUID | None = None) -> CartView:
        return self.carts.add(user, variant_id, receipt_id)

    def set_quantity(self, user: User, item_id: uuid.UUID, quantity: int) -> CartView:
        return self.carts.set_quantity(user, item_id, quantity)

    def remove(self, user: User, item_id: uuid.UUID) -> CartView:
        return self.carts.remove(user, item_id)
