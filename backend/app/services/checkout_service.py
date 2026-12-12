"""Checkout preparation. Everything is re-read from the catalogue at this moment, so the customer
sees the latest price and stock on record, not what was true when they added the laptop. A price
on record is not always today's shop price, so a price without current evidence is pointed out."""

import hashlib
import json
from datetime import UTC, datetime, timedelta
from decimal import Decimal

from sqlalchemy.orm import Session

from app.core.errors import AppError, ConflictError
from app.db.transaction import transaction
from app.models import CheckoutApproval, ProductVariant, User
from app.schemas.checkout import ApprovalRead, ApprovalRequest, CheckoutLine, CheckoutSummary
from app.services.cart_service import CartService
from app.services.evidence_service import EvidenceService
from app.services.inventory_service import stock_problem

APPROVAL_VALID_FOR = timedelta(minutes=15)
CURRENT_PRICE = {"verified", "partially_verified"}
PRICE_STATUS_TEXT = {
    "outdated": "more than 30 days old",
    "unverified": "not confirmed by a source",
    "conflicting": "disputed by its sources",
}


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
                status = self._price_status(v)
                if status not in CURRENT_PRICE:
                    reason = PRICE_STATUS_TEXT.get(status, "not backed by any source")
                    notices.append(f"The price on record for {name} is {reason}, so it may not be today's shop price.")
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

    def _price_status(self, variant: ProductVariant) -> str | None:
        ledger = EvidenceService(self.db).ledger(variant.id)
        return next((c.status for c in ledger.claims if c.claim == "listed_price"), None)

    def approve(self, user: User, request: ApprovalRequest) -> ApprovalRead:
        summary = self.prepare(user)
        if summary.blockers:
            raise ConflictError(" ".join(summary.blockers), code="checkout_blocked")
        if request.fingerprint != summary.fingerprint:
            raise ConflictError(
                "Prices or items changed since you reviewed this order. Review it again before approving.",
                code="summary_changed",
            )
        if summary.requires_acknowledgement and not request.acknowledge_price_changes:
            raise AppError("Confirm that you have seen the price changes first.", code="acknowledgement_required")
        approval = CheckoutApproval(
            user_id=user.id,
            fingerprint=summary.fingerprint,
            total_amount=summary.total,
            acknowledged_changes=request.acknowledge_price_changes,
            expires_at=datetime.now(UTC) + APPROVAL_VALID_FOR,
        )
        with transaction(self.db):
            self.db.add(approval)
        return ApprovalRead(approval_id=approval.id, total=approval.total_amount, expires_at=approval.expires_at)
