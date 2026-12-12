# Agent design

Status: initial design (commit 01). Agents are implemented from commit 19 onward.

| Agent | Input | Output | LLM role | Deterministic role |
| --- | --- | --- | --- | --- |
| Intent | Free-text request, earlier answers | Structured requirements, follow-up questions | Extraction into a strict schema | Validation; nothing missing is assumed |
| Research | Requirements | Candidate variants, evidence, gaps, conflicts | Optional summary | Catalogue queries, evidence and freshness checks |
| Decision | Requirements, research | Scores, BUY / WAIT / ALTERNATIVE / AVOID, receipt | Explanation of computed results | Comparison, scoring, verdict rules |
| Shopping | Exact variant | Cart state | None | Add, remove, quantity, price and stock checks |
| Checkout | Cart, explicit approval | Sandbox order or safe failure | None | Revalidation, idempotency, locked stock |
| Ownership | Order | Status, warranty, support where evidenced | Answers from stored facts | Order and evidence lookup |

## Error handling

- Invalid LLM output is rejected by Pydantic validation and retried once, then surfaced as a
  clear error state.
- A failed node returns an error state to the graph instead of raising through it.
- Every node run is recorded in `agent_execution_logs`.

## Gemini client (commit 17)

`app/llm/client.py` wraps the `google-genai` SDK:

- The model is `GEMINI_MODEL` (default `gemini-3.8-flash`); the key is `GEMINI_API_KEY`, read only
  on the backend.
- `generate_structured(prompt, Schema)` requests JSON that matches a Pydantic schema and validates
  it. Invalid output is retried once, then raises `LLMInvalidOutputError`.
- Timeouts (`GEMINI_TIMEOUT_SECONDS`) raise `LLMTimeoutError`; other API failures raise `LLMError`.
  The API turns these into an `ai_unavailable` error with a safe message.
- Tests use a fake SDK object, so they verify NIRNAY's handling without calling Google. A live
  call needs a real key and is not part of the automated suite.

## Prompts and structured outputs (commit 18)

- Prompts live in `app/agents/prompts/`, one module per agent, each a versioned `PromptTemplate`
  (`intent.extract`, `research.summarise`, `decision.explain`). Rendering fails loudly on a missing
  or unexpected value.
- The formats Gemini must return are in `app/agents/schemas.py` (`IntentExtraction`,
  `ResearchSummary`, `DecisionExplanation`). They forbid unknown fields and bound every value.
- `app/agents/grounding.py` finds numbers in generated text that do not appear in the computed
  facts, so an explanation that invents a figure can be rejected.

## Intent Agent (commit 19)

`app/agents/intent_agent.py`. Input: the message, earlier messages and the last requirements.
Output: validated `IntentExtraction`, follow-up questions, missing essentials, discarded values.

- Gemini extracts with the `intent.extract` prompt; the agent then checks the result.
- A budget is kept only if the shopper actually wrote that amount (`app/agents/budget.py` reads
  70000, 70,000, 70k, ₹70k and 1.2 lakh). Otherwise it is discarded and asked for.
- Budget and main use are essential; missing ones always produce a plain question.
- New answers merge into earlier requirements; an unsaid field never erases a known one.
- Every turn is stored in `customer_requirements` with the prompt version.

## Research Agent (commit 22)

`app/agents/research_agent.py`. Input: complete requirements. Output: the research service's
candidates (unchanged), and optionally a Gemini summary.

- Gemini receives only the candidates' facts and may describe them; it cannot add or remove
  candidates.
- A summary that contains a number not present in the facts is rejected (`summary_status:
  rejected`). A Gemini failure or missing key gives `unavailable`; the research still returns.

## Decision Agent (commit 25)

`app/agents/decision_agent.py`. Input: requirements, the compared variants with their scores and
evidence statuses, and optionally the laptop the customer is deciding on. Output: a verdict with
reasons and confidence, and an explanation.

- The verdict comes from `app/decision/verdict.py` (rules in `docs/DECISION_ENGINE.md`). Gemini
  never sees a choice to make; it gets the computed result and the `decision.explain` prompt.
- An explanation is replaced by a plain template built from the same facts when Gemini is not
  configured or fails, when it names a number that is not in the facts, or when its headline
  names a different verdict. `explanation_source` says which one the customer sees.
