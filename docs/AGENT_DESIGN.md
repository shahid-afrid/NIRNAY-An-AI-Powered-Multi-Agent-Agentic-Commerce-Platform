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

## Workflow (commit 27, `app/workflow/`)

LangGraph coordinates the agents. They share one `JourneyState` (`state.py`); each agent returns
only the keys it changes, and `steps` collects an append-only record of every agent run.

- **Routing** (`routing.py`): after every step the router picks the first stage, in journey
  order, that still has work to do and that the customer's goal needs. `decide` stops after the
  Decision Agent, `buy` after checkout, and `track` runs only the Ownership Agent. A returning
  customer does not repeat finished stages.
- **Stopping for the customer**: an agent that needs an answer, a choice or an approval sets
  `awaiting` and the run ends there. Nothing is guessed on the customer's behalf.
- **Failures** (`graph.py`): every node is wrapped. An application error becomes `error`
  (agent, code, message) and stops the run; an unexpected exception is logged and reported with a
  generic message, so internals never reach the customer.
- LangGraph brings in `langchain-core`; NIRNAY keeps its own Gemini client and prompt registry
  instead of adding a second model wrapper.

### Intent and research in the workflow (commit 28, `app/workflow/nodes.py`)

The nodes call the same services as the step-by-step endpoints, so both give the same result.
The Intent node reads a new message (or reloads a saved session), and any new requirements
clear earlier research and decisions so stale results are never shown. It stops with
`awaiting: requirements` while budget or main use is missing. The Research node stops with
`awaiting: change_requirements` when nothing in the catalogue fits, instead of offering laptops
that do not.

### Decision in the workflow (commit 29)

The Decision node decides on the laptops the customer picked, or else on the top four research
matches in research order, and saves the receipt. After the verdict the run ends with
`next_actions`, the sensible choices for that verdict; none of them happens automatically:

| Verdict | Next actions offered |
| --- | --- |
| BUY | add to cart, compare more |
| WAIT | check again later, compare more |
| ALTERNATIVE | decide on the alternative, keep my choice |
| AVOID | change requirements, compare more |

### Shopping in the workflow (commit 30)

With the goal `buy`, the Shopping node adds the decided laptop to the cart, linked to its
Decision Receipt and with the price at that moment, so checkout can show any change since.

- A BUY verdict goes straight to the cart. Any other verdict stops with
  `awaiting: confirm_despite_verdict`; the laptop is added only when the customer sends
  `confirm_despite_verdict: true`. NIRNAY never pushes a laptop it did not recommend.
- Adding is idempotent, so running the journey again never adds a duplicate.
- Out-of-stock laptops are left out by research and refused by the cart.
- A purchase always rests on a fresh verdict: the journey decides again before adding.

### Checkout and ownership in the workflow (commit 31)

- The Checkout node re-reads every cart line from the catalogue: today's price and stock, the
  change since the laptop was added, and the total. An unknown price, an out-of-stock laptop or
  an empty cart is a blocker (`awaiting: resolve_checkout_issues`). Otherwise the run stops with
  `awaiting: approval`. The journey never places an order or starts a payment by itself.
- Every summary is marked as a sandbox checkout: no real order is placed and no money moves.
- With the goal `track`, only the Ownership node runs and lists the customer's own orders.

### Execution tracking (commit 32)

Every journey run gets a `run_id`, and each agent step is saved in `agent_execution_logs`
(agent, status, start time, duration, short detail, error code on failure), linked to the
customer and the session. `GET /assistant/sessions/{id}/activity` shows a session's steps to its
owner only. The log never stores prompts, model output or personal details beyond the ids.

## Shopping Agent (commit 33, `app/agents/shopping_agent.py`)

Cart operations (add, change quantity, remove) and an honest read of the price. Shops price the
same laptop differently and sale prices are often measured against an inflated list price, so
the agent uses only prices NIRNAY observed (`product_prices`):

- **Offers**: the latest price per shop from the last 30 days, cheapest first.
- **Deal check** against the lowest price seen in the last 90 days: `good_price` (within 2% of
  that low), `above_recent_low` (says by how much), `not_enough_history` (fewer than 3 prices
  on record) or `no_recent_offer`.
- Quantity is 1 to 3 per laptop, so a slipped digit cannot become a large order. Customers can
  only change their own cart.

## Ownership Agent (commit 41, `app/agents/ownership_agent.py`)

After a purchase, the facts a customer needs are scattered across the invoice, the brand's site
and the shop's policy page. The agent keeps them in one place, and only says what a source says:

- **Warranty and return window** come from evidence records with the claims `warranty_months` and
  `return_window_days`. No source means `unknown`, sources that disagree are listed side by side
  (`conflicting`) with no date, and unverified sources are shown as `unconfirmed`. The period is
  counted from the order date, and the note says so.
- **Timeline**: order created, then each sandbox payment (paid with its reference, or declined
  with the reason). A declined order bought nothing, so nothing covers it.
- **Questions** ("Can I still return it?") are answered from the order record. Gemini words the
  answer; one that adds a number not in the record, or calls a sandbox order shipped, delivered or
  refunded, is replaced by a template answer built from the same record.
- Sandbox orders always carry a note that no warranty or return window is really running.
- The `track` journey returns these records for the customer's recent orders.
