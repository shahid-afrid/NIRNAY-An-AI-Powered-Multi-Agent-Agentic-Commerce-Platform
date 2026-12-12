"""Checkout preparation. Everything is re-read from the catalogue at this moment, so the customer
sees today's price and stock, not what was true when they added the laptop."""

import hashlib
import json
from decimal import Decimal

from sqlalchemy.orm import Session

from app.models import ProductVariant, User
from app.schemas.checkout import CheckoutLine, CheckoutSummary
from app.services.cart_service import CartService
from app.services.inventory_service import stock_problem


def _rupees(amount: Decimal) -> str:
    return f"₹{amount:,.0f}"


def fingerprint(lines: list[CheckoutLine], total: Decimal) -> str:
    content = [[str(line.variant_id), line.quantity, str(line.unit_price)] for line in lines] + [str(total)]
    return hashlib.sha256(json.dumps(content).encode()).hexdigest()[:32]


class CheckoutService:
    def __init__(self, db: Session):
        self.db = db

    def prepare(self, user: User) -> CheckoutSummary:
        cart = CartService(self.db).get_or_create(user)
        lines, blockers, notices, total = [], [], [], Decimal(0)
        if not cart.items:
            blockers.append("Your cart is empty.")
        for item in sorted(cart.items, key=lambda i: i.created_at):
            v = self.db.get(ProductVariant, item.variant_id)
            name = f"{v.product.brand} {v.product.family} ({v.variant_name})"
            price = v.listed_price
            change = None
            if price is None:
                blockers.append(f"The price of {name} has not been checked, so it cannot be paid for.")
            else:
                total += price * item.quantity
                if item.price_at_add is not None and price != item.price_at_add:
                    change = price - item.price_at_add
                    direction = "up" if change > 0 else "down"
                    notices.append(
                        f"{name} is {_rupees(abs(change))} {direction} since you added it "
                        f"({_rupees(item.price_at_add)} to {_rupees(price)})."
                    )
            problem = stock_problem(v, item.quantity)
            if problem:
                blockers.append(problem)
            if v.availability == "out_of_stock":
                blockers.append(f"Shops list {name} as out of stock.")
            lines.append(CheckoutLine(
                variant_id=v.id, sku=v.sku, name=name, quantity=item.quantity, unit_price=price,
                price_at_add=item.price_at_add, price_change=change,
                line_total=None if price is None else price * item.quantity, availability=v.availability,
            ))
        return CheckoutSummary(
            lines=lines,
            total=total,
            blockers=blockers,
            notices=notices,
            requires_acknowledgement=any(line.price_change for line in lines),
            fingerprint=fingerprint(lines, total),
        )
