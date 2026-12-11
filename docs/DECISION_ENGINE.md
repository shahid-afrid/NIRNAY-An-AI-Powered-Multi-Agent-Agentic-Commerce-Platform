# Decision engine

Status: initial design (commit 01). Implemented in commits 23 to 26.

## Principles

- Scores are computed by Python functions, never by the LLM.
- Weights are configurable and documented here when implemented.
- Scoring depends on the customer's requirements; a gaming laptop does not outscore a light
  student laptop by default.
- Missing evidence is never treated as positive and is shown in the score breakdown.

## Planned score components

Requirement fit, performance suitability, value for money, reliability evidence, battery and
portability, and known limitations.

## Evidence statuses

Verified, partially verified, conflicting, unverified, outdated.

## Outcomes

BUY, WAIT, ALTERNATIVE, AVOID.

## Decision Receipt contents

Requirements, budget, intended usage, selected product and exact variant, specifications,
requirement matching, advantages, disadvantages, risks, price and value assessment,
alternatives, evidence sources, missing information, final recommendation, reasoning.
