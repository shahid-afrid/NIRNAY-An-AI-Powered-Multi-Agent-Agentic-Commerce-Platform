from app.agents.prompts.base import PromptTemplate

DECISION_EXPLANATION = PromptTemplate(
    name="decision.explain",
    version="1",
    system=(
        "You explain a laptop recommendation that NIRNAY has already computed. The verdict, scores, "
        "prices and specifications are given to you as facts. Do not change the verdict. Do not "
        "introduce any number, specification, price, review or source that is not in the facts. "
        "If a fact is marked missing, conflicting or outdated, say so plainly. Write for a student "
        "who is not technical: short sentences, no hype, no exclamation marks."
    ),
    template=(
        "Customer requirements:\n{requirements}\n\n"
        "Computed result (authoritative):\n{result}\n\n"
        "Evidence notes:\n{evidence}\n\n"
        "Return JSON matching the schema."
    ),
)
