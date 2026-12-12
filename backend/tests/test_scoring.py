import uuid
from decimal import Decimal

from app.agents.schemas import IntentExtraction
from app.decision.comparison import compare
from app.decision.scoring import score, score_comparison, weights_for
from app.schemas.product import VariantWithProduct


def variant(sku, **specs):
    base = dict(id=uuid.uuid4(), product_id=uuid.uuid4(), currency="INR", sku=sku, variant_name=sku,
                brand="B", family="F", model=sku)
    return VariantWithProduct(**base, **specs)


FULL = dict(processor="Core i5", ram_gb=16, storage_gb=512, gpu="Intel Arc Graphics", display_size_in=Decimal("14"),
            battery_wh=Decimal("57"), weight_kg=Decimal("1.48"), listed_price=Decimal("65000"), cpu_cores=8)
ALL_VERIFIED = {k: "verified" for k in ("processor", "ram_gb", "storage_gb", "gpu", "display_size_in",
                                         "battery_wh", "weight_kg", "listed_price")}
STUDENT = IntentExtraction(primary_use="programming", budget_max_inr=70000, portability_importance="high")


def scored(req, v, statuses):
    row = compare(req, [v]).candidates[0]
    return score(req, v, row, statuses)


def test_weights_follow_the_customer_and_sum_to_100():
    for req in (IntentExtraction(), STUDENT, IntentExtraction(primary_use="gaming", budget_flexible=False)):
        assert sum(weights_for(req).values()) == 100
    assert weights_for(STUDENT)["battery_portability"] > weights_for(IntentExtraction())["battery_portability"]
    assert weights_for(IntentExtraction(primary_use="gaming"))["performance"] > 20


def test_score_is_reproducible():
    v = variant("thin", **FULL)
    assert scored(STUDENT, v, ALL_VERIFIED) == scored(STUDENT, v, ALL_VERIFIED)


def test_missing_data_never_scores_points():
    v = variant("empty")
    result = scored(STUDENT, v, {})
    assert result.total == 0
    assert all(c.points == 0 for c in result.components)
    assert "Price" in result.missing_evidence and "Weight" in result.missing_evidence


def test_better_evidence_scores_higher_for_the_same_laptop():
    v = variant("thin", **FULL)
    unverified = {k: "unverified" for k in ALL_VERIFIED}
    assert scored(STUDENT, v, ALL_VERIFIED).total > scored(STUDENT, v, unverified).total


def test_unknown_price_gives_no_value_points():
    v = variant("thin", **{**FULL, "listed_price": None})
    value = next(c for c in scored(STUDENT, v, ALL_VERIFIED).components if c.key == "value")
    assert value.points == 0 and value.missing == ["Price"]


def test_over_budget_loses_value_points():
    cheap = variant("cheap", **FULL)
    dear = variant("dear", **{**FULL, "listed_price": Decimal("90000")})
    points = {s.sku: next(c.points for c in s.components if c.key == "value")
              for s in (scored(STUDENT, cheap, ALL_VERIFIED), scored(STUDENT, dear, ALL_VERIFIED))}
    assert points["cheap"] > 0 and points["dear"] == 0


def test_limitations_are_listed_and_deducted():
    v = variant("ml-1", **{**FULL, "ram_upgradeable": False, "availability": "out_of_stock"})
    req = IntentExtraction(primary_use="machine_learning", budget_max_inr=70000)
    statuses = {**ALL_VERIFIED, "ram_gb": "conflicting"}
    result = scored(req, v, statuses)
    reasons = [item.reason for item in result.limitations]
    assert "Out of stock" in reasons and any("upgraded" in r for r in reasons)
    assert "Sources disagree on: memory" in reasons
    assert result.total == sum(c.points for c in result.components) - sum(i.points for i in result.limitations)


def test_light_student_laptop_beats_gaming_laptop_for_a_student():
    thin = variant("thin", **FULL)
    gamer = variant("gamer", **{**FULL, "gpu": "NVIDIA GeForce RTX 4050 Laptop GPU", "listed_price": Decimal("79490"),
                                "weight_kg": Decimal("2.29"), "battery_wh": Decimal("70"), "refresh_rate_hz": 144})
    statuses = {str(v.id): ALL_VERIFIED for v in (thin, gamer)}
    result = score_comparison(STUDENT, [gamer, thin], compare(STUDENT, [gamer, thin]), statuses)
    assert [s.sku for s in result.scores] == ["thin", "gamer"]

    gamer_req = IntentExtraction(primary_use="gaming", budget_max_inr=85000)
    result = score_comparison(gamer_req, [thin, gamer], compare(gamer_req, [thin, gamer]), statuses)
    assert result.scores[0].sku == "gamer"
