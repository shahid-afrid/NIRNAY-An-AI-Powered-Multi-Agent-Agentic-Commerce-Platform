import pytest
from pydantic import ValidationError

from app.agents.grounding import ungrounded_numbers
from app.agents.prompts import PROMPTS, INTENT_EXTRACTION
from app.agents.schemas import DecisionExplanation, IntentExtraction


def test_every_prompt_has_name_version_and_renders():
    for name, prompt in PROMPTS.items():
        assert prompt.name == name and prompt.version
        rendered = prompt.render(**{f: f"<{f}>" for f in prompt.fields})
        assert all(f"<{f}>" in rendered for f in prompt.fields)


def test_render_rejects_missing_and_unexpected_values():
    with pytest.raises(KeyError):
        INTENT_EXTRACTION.render(message="hi")
    with pytest.raises(KeyError):
        INTENT_EXTRACTION.render(message="hi", previous="", extra="x")


def test_intent_schema_rejects_unknown_fields_and_impossible_budgets():
    with pytest.raises(ValidationError):
        IntentExtraction.model_validate({"budget_max_inr": 70000, "favourite_colour": "blue"})
    with pytest.raises(ValidationError):
        IntentExtraction.model_validate({"budget_max_inr": 5})
    with pytest.raises(ValidationError):
        IntentExtraction.model_validate({"follow_up_questions": ["a", "b", "c", "d"]})
    ok = IntentExtraction.model_validate({"budget_max_inr": 70000, "primary_use": "programming"})
    assert ok.customer_type is None  # not said, so not assumed


def test_decision_schema_is_bounded():
    with pytest.raises(ValidationError):
        DecisionExplanation.model_validate({"headline": "x" * 200, "why": "y"})


def test_grounding_flags_invented_numbers():
    facts = "price 79,490 INR; ram 16 GB; score 72.5"
    assert ungrounded_numbers("It costs ₹79,490 and has 16 GB.", facts) == set()
    assert ungrounded_numbers("Scores 72.50 overall.", facts) == set()
    assert ungrounded_numbers("Battery lasts 11 hours.", facts) == {"11"}
