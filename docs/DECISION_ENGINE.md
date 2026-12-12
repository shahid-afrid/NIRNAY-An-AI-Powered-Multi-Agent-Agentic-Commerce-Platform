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

## Score (commit 24, `app/decision/scoring.py`)

Each component is a fraction from 0 to 1 times its weight, out of 100 in total. Any part of a
component with no data scores 0 and is listed under `missing_evidence`, so unknowns never help.

| Component | Base weight | How it is measured |
| --- | --- | --- |
| Requirement fit | 40 | Average of the comparison checks: met 1, partly 0.5, not met or unknown 0 |
| Performance for your use | 20 | Memory against the target, processor cores against 4 (8 for heavy work), dedicated graphics when needed, 120 Hz for gaming |
| Value for money | 15 | Requirement fit times 1 within budget, 0.5 up to 10% over, 0 beyond; needs a known price and budget |
| Evidence quality | 15 | Per key spec: verified 1, partially verified 0.75, unverified or outdated 0.25, conflicting or missing 0 |
| Battery and portability | 10 | Battery against 60 Wh; weight from 1.4 kg (full) down to 2.5 kg (none) |

Weights shift with the customer (always summing to 100):

- Portability or battery very important: battery and portability +10, performance −5, fit −5.
- Gaming, video editing, design, ML or local training: performance +5, battery and portability −5.
- Budget not flexible: value +5, fit −5.

Limitations are deducted after the components: out of stock −10, memory that cannot be upgraded
for heavy work −5, and −3 per conflicting claim (at most −9). The total never goes below 0.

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

## Verdict (commit 25, `app/decision/verdict.py`)

The laptop being decided on is the one the customer picked, or the highest score. Rules run in
this order and every rule that fires is returned as a reason:

1. **AVOID** when it misses a hard requirement (dedicated graphics, operating system), costs more
   than 10% over budget, or scores under 35. If another compared laptop has none of these
   problems and scores higher, the verdict is **ALTERNATIVE** with that laptop instead.
2. **ALTERNATIVE** when another compared laptop without those problems scores at least 8 points
   higher.
3. **WAIT** when the price is unknown or its evidence is not verified or partially verified
   (outdated, conflicting, unverified or missing), when it is out of stock, when any requirement
   check is unknown, or when it scores under 60.
4. **BUY** otherwise.

Confidence is high when evidence quality earns at least 75% of its weight and nothing is
missing, medium from 40%, and low below that.

## Decision Receipts (commit 26, `app/services/receipt_service.py`)

Every verdict saves a receipt in `decision_receipts`, linked to the customer, the shopping
session and the exact variant. The receipt is a snapshot and is never edited. It records:

- the requirements as they stood, the product and exact variant, and its specifications;
- each requirement check, the score components with their points, and deducted limitations;
- advantages, disadvantages and risks (limitations, unconfirmed requirements, price problems);
- the price on record with its evidence status and the value-for-money assessment;
- the other laptops compared, with their scores;
- every evidence record behind the laptop: claim, value, source, link, check date and status;
- missing information, the verdict with every rule that fired, and the explanation with where it
  came from (`gemini` or `template`);
- `rules_version`, so a receipt can be read against the rules that produced it.

Reopening a receipt compares it with the catalogue today and lists what changed (price,
stock, or the configuration being removed), because an old verdict must not pass for a
current one. Receipts can be printed or saved as PDF from the receipt page.
