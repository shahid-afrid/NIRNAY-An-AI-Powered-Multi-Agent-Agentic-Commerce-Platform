from datetime import date
from decimal import Decimal

from app.models import User
from app.services.ownership_service import OwnershipService
from tests.test_ownership_agent import sandbox_order
from tests.test_sandbox_checkout import approve, place


def test_overview_lists_owned_laptops_and_dates_soonest_first(client, db):
    order, headers = sandbox_order(client, db, warranty_months="12", return_window_days="7")

    overview = client.get("/api/v1/ownership", headers=headers).json()
    assert [laptop["order_id"] for laptop in overview["laptops"]] == [order["id"]]
    assert [(d["kind"], d["soon"]) for d in overview["coming_up"]] == [("returns", True), ("warranty", False)]
    assert overview["coming_up"][0]["days_left"] == 7
    assert overview["open_questions"] == []
    assert Decimal(overview["total_paid"]) == Decimal(order["total_amount"]) and overview["any_sandbox"] is True


def test_gaps_in_the_sources_become_open_questions(client, db):
    _, headers = sandbox_order(client, db)
    overview = client.get("/api/v1/ownership", headers=headers).json()
    assert overview["coming_up"] == []
    assert [(q["kind"], q["status"]) for q in overview["open_questions"]] == [("warranty", "unknown"), ("returns", "unknown")]
    assert "Check the invoice" in overview["open_questions"][0]["note"]


def test_periods_that_have_ended_are_not_coming_up(client, db):
    sandbox_order(client, db, warranty_months="12", return_window_days="7")
    user = db.query(User).one()
    later = OwnershipService(db).overview(user, today=date.today().replace(year=date.today().year + 2))
    assert later.coming_up == [] and later.open_questions == []
    assert {c.status for c in later.laptops[0].coverage} == {"ended"}


def test_declined_attempts_and_other_customers_add_nothing(client, db):
    from tests.test_checkout_approval import ready

    _, headers = ready(client, db)
    place(client, headers, approve(client, headers), outcome="decline")
    mine = client.get("/api/v1/ownership", headers=headers).json()
    assert mine["laptops"] == [] and mine["total_paid"] == "0" and mine["any_sandbox"] is False
