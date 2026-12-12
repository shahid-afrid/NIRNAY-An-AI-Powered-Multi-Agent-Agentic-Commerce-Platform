# Decision engine

Status: initial design (commit 01). Implemented in commits 23 to 26.

## Principles

- Scores are computed by Python functions, never by the LLM.
- Weights are configurable and documented here when implemented.
- Scoring depends on the customer's requirements; a gaming laptop does not outscore a light
  student laptop by default.
- Missing evidence is never treated as positive and is shown in the score breakdown.

## Comparison engine (commit 23, `app/decision/`)

Requirement targets come from what the customer said (`rules.py`), each with its reason:

| Target | Rule |
| --- | --- |
| Budget | Price at or under budget is met; up to 10% over is partly met; unknown price is unknown |
| Memory | Customer's minimum if given; 16 GB for gaming, video editing, local ML training, coding, ML or design; otherwise 8 GB |
| Storage | 512 GB for coding and heavy work, otherwise 256 GB |
| Dedicated graphics | Required when asked for, or for gaming or local model training |
| Smooth display | 120 Hz or more for gaming |
| Easy to carry | 1.5 kg or less when very important, 1.8 kg when somewhat important |
| Battery | 55 Wh or more when very important, 45 Wh when somewhat important |
| Operating system | Matches a stated Windows or macOS preference |

Each variant gets met, partly, not met or **unknown** per target; unknown is never counted as met.
Advantages and disadvantages relative to the other compared variants (price, memory, storage,
battery, weight, refresh rate, dedicated GPU, non-upgradeable memory) use only known values.
Comparisons are saved in `product_comparisons`.

## Planned score components

Requirement fit, performance suitability, value for money, reliability evidence, battery and
portability, and known limitations.

## Evidence rules (implemented in commit 16, `app/services/evidence_service.py`)

Statuses: verified, partially verified, conflicting, unverified, outdated.

- Every claim about a variant is a row in `product_evidence` with its value, source name, source
  URL (empty when there is none, never invented), retrieval time, status and notes.
- If records for the same claim disagree on the value, the claim is **conflicting**. Both values
  are kept and shown; the system does not choose one.
- A record older than its freshness window is **outdated**: prices after 30 days, specifications
  after 2 years.
- A claim's status is its weakest record's status, in the order conflicting < outdated <
  unverified < partially verified < verified.
- A key specification (processor, RAM, storage, GPU, display size, battery, weight, price) is
  **missing** when the variant has no value for it or no evidence backs the value.

## Outcomes

BUY, WAIT, ALTERNATIVE, AVOID.

## Decision Receipt contents

Requirements, budget, intended usage, selected product and exact variant, specifications,
requirement matching, advantages, disadvantages, risks, price and value assessment,
alternatives, evidence sources, missing information, final recommendation, reasoning.
