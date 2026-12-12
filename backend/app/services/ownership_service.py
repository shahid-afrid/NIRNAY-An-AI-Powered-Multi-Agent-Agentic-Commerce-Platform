import uuid
from collections import defaultdict
from datetime import UTC, date, datetime
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.agents.ownership_agent import COVERAGE_CLAIMS, PERIODS, SANDBOX_NOTE, OwnershipAgent, coverage
from app.core.errors import NotFoundError
from app.llm.client import GeminiClient
from app.models import Order, Payment, ProductEvidence, User
from app.schemas.ownership import (
    Deadline,
    OpenQuestion,
    OwnedItem,
    OwnedLaptop,
    OwnershipAnswer,
    OwnershipOverview,
    OwnershipRead,
    TimelineEvent,
)

# A running period is flagged as soon when this few days are left.
SOON_DAYS = {"returns": 7, "warranty": 30}


def _rupees(amount) -> str:
    return f"₹{amount:,.0f}"


class OwnershipService:
    def __init__(self, db: Session, llm: GeminiClient | None = None):
        self.db = db
        self.agent = OwnershipAgent(llm)

    def _order(self, user: User, order_id: uuid.UUID) -> Order:
        order = self.db.get(Order, order_id)
        if order is None or order.user_id != user.id:
            raise NotFoundError("Order not found.")
        return order

    def _evidence(self, order: Order) -> dict[uuid.UUID, list[ProductEvidence]]:
        variant_ids = [item.variant_id for item in order.items]
        found: dict[uuid.UUID, list[ProductEvidence]] = defaultdict(list)
        if variant_ids:
            rows = self.db.scalars(
                select(ProductEvidence).where(ProductEvidence.variant_id.in_(variant_ids),
                                              ProductEvidence.claim.in_(COVERAGE_CLAIMS))
            )
            for row in rows:
                found[row.variant_id].append(row)
        return found

    def _timeline(self, order: Order) -> list[TimelineEvent]:
        events = [TimelineEvent(at=order.created_at, title="Order created",
                                detail=f"{_rupees(order.total_amount)} for {sum(i.quantity for i in order.items)} item(s)")]
        payments = self.db.scalars(select(Payment).where(Payment.order_id == order.id).order_by(Payment.created_at))
        for payment in payments:
            if payment.status == "succeeded":
                events.append(TimelineEvent(at=payment.created_at, title="Paid in the sandbox",
                                            detail=f"Reference {payment.reference}. No money moved."))
            else:
                events.append(TimelineEvent(at=payment.created_at, title="Payment declined",
                                            detail=payment.failure_reason))
        return events

    def record(self, user: User, order_id: uuid.UUID, today: date | None = None) -> OwnershipRead:
        """What the customer owns from this order and what covers it, from stored records only."""
        order = self._order(user, order_id)
        today = today or datetime.now(UTC).date()
        start = order.created_at.date()
        evidence = self._evidence(order)
        items = [
            OwnedItem(
                variant_id=item.variant_id,
                name=item.variant_name_snapshot,
                quantity=item.quantity,
                unit_price=item.unit_price,
                # A failed order bought nothing, so nothing covers it.
                coverage=[coverage(kind, evidence[item.variant_id], start, today) for kind in PERIODS]
                if order.status == "confirmed" else [],
            )
            for item in order.items
        ]
        return OwnershipRead(
            order_id=order.id, status=order.status, is_sandbox=order.is_sandbox, placed_at=order.created_at,
            total_amount=order.total_amount, currency=order.currency, items=items, timeline=self._timeline(order),
            sandbox_note=SANDBOX_NOTE if order.is_sandbox else None,
        )

    def overview(self, user: User, today: date | None = None) -> OwnershipOverview:
        """Every laptop from the customer's confirmed orders, the dates coming up, and what no source answers."""
        today = today or datetime.now(UTC).date()
        orders = self.db.scalars(
            select(Order).where(Order.user_id == user.id, Order.status == "confirmed").order_by(Order.created_at.desc())
        ).all()
        laptops, coming_up, open_questions = [], [], []
        for order in orders:
            record = self.record(user, order.id, today)
            for item in record.items:
                laptops.append(OwnedLaptop(
                    order_id=order.id, variant_id=item.variant_id, name=item.name, quantity=item.quantity,
                    unit_price=item.unit_price, placed_at=record.placed_at, is_sandbox=record.is_sandbox,
                    coverage=item.coverage,
                ))
                for cover in item.coverage:
                    if cover.ends_on is not None and cover.days_left is not None and cover.days_left >= 0:
                        coming_up.append(Deadline(
                            order_id=order.id, name=item.name, kind=cover.kind, label=cover.label, status=cover.status,
                            ends_on=cover.ends_on, days_left=cover.days_left,
                            soon=cover.days_left <= SOON_DAYS[cover.kind],
                        ))
                    elif cover.status in ("unknown", "conflicting"):
                        open_questions.append(OpenQuestion(
                            order_id=order.id, name=item.name, kind=cover.kind, label=cover.label, status=cover.status,
                            note=cover.note,
                        ))
        coming_up.sort(key=lambda d: d.days_left)
        return OwnershipOverview(
            laptops=laptops, coming_up=coming_up, open_questions=open_questions,
            total_paid=sum((o.total_amount for o in orders), start=Decimal("0")),
            any_sandbox=any(o.is_sandbox for o in orders),
        )

    def ask(self, user: User, order_id: uuid.UUID, question: str, today: date | None = None) -> OwnershipAnswer:
        today = today or datetime.now(UTC).date()
        return self.agent.answer(self.record(user, order_id, today), question.strip(), today)
