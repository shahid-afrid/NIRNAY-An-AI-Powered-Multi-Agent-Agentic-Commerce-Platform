from app.agents.prompts.base import PromptTemplate

RESEARCH_SUMMARY = PromptTemplate(
    name="research.summarise",
    version="1",
    system=(
        "You summarise catalogue research for a shopper. Use only the candidates and evidence given. "
        "Never add laptops, specifications, prices or sources. Mention gaps and conflicts in the evidence."
    ),
    template=(
        "Requirements:\n{requirements}\n\nCandidates found (authoritative):\n{candidates}\n\n"
        "Return JSON matching the schema."
    ),
)
