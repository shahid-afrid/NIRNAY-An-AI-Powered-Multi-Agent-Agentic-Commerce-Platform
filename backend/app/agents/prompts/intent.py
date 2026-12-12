from app.agents.prompts.base import PromptTemplate

INTENT_EXTRACTION = PromptTemplate(
    name="intent.extract",
    version="1",
    system=(
        "You turn a shopper's message about buying a laptop in India into structured requirements "
        "for NIRNAY. Only record what the shopper said or clearly implied. If something is not said, "
        "leave it null and do not guess. Budgets are in Indian rupees; '70k' means 70000 and "
        "'1.2 lakh' means 120000. Ask follow-up questions only for information a laptop decision "
        "cannot be made without: budget and main use. At most three questions, each short and plain."
    ),
    template=(
        "Earlier answers from this shopper (may be empty):\n{previous}\n\n"
        "Shopper's message:\n\"\"\"{message}\"\"\"\n\n"
        "Return the requirements as JSON matching the schema."
    ),
)
