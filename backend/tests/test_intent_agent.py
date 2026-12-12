from app.agents.budget import rupee_amounts
from app.agents.intent_agent import IntentAgent
from app.agents.schemas import IntentExtraction
from tests.fakes.llm import ScriptedLLM

CSE_MESSAGE = "I am a CSE student. I need a laptop under ₹70,000 for coding, machine learning basics and college work."


def test_reads_indian_rupee_amounts():
    assert rupee_amounts("under 70k") == {70000}
    assert rupee_amounts("₹70,000 max") == {70000}
    assert rupee_amounts("around 1.2 lakh") == {120000}
    assert rupee_amounts("16 GB RAM") == set()


def test_extracts_the_spec_example():
    llm = ScriptedLLM({
        "customer_type": "cs_student", "budget_max_inr": 70000, "primary_use": "programming",
        "secondary_uses": ["machine_learning", "college_work"], "ml_workload": "learning_basics",
    })
    result = IntentAgent(llm).run(CSE_MESSAGE)
    assert result.is_complete
    assert result.requirements.budget_max_inr == 70000
    assert result.requirements.needs_dedicated_gpu is None  # not said, so not assumed
    assert CSE_MESSAGE in llm.prompts[0]


def test_invented_budget_is_discarded_and_asked_for():
    llm = ScriptedLLM({"primary_use": "gaming", "budget_max_inr": 90000})
    result = IntentAgent(llm).run("I want a laptop for gaming")
    assert result.requirements.budget_max_inr is None
    assert result.discarded == ["budget_max_inr"]
    assert result.missing_essentials == ["budget_max_inr"]
    assert any("spend" in q for q in result.follow_up_questions)


def test_asks_for_both_essentials_when_message_is_vague():
    result = IntentAgent(ScriptedLLM({})).run("help me pick a laptop")
    assert set(result.missing_essentials) == {"budget_max_inr", "primary_use"}
    assert len(result.follow_up_questions) == 2


def test_follow_up_answer_merges_with_earlier_requirements():
    first = IntentExtraction(primary_use="programming", customer_type="student")
    llm = ScriptedLLM({"budget_max_inr": 60000})
    result = IntentAgent(llm).run("60k is my limit", history=["laptop for coding"], previous=first)
    assert result.is_complete
    assert result.requirements.primary_use == "programming"
    assert result.requirements.budget_max_inr == 60000
