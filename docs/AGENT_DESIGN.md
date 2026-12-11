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
