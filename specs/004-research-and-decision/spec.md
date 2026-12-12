# Feature Specification: Research, comparison and decision

**Feature Branch**: `004-research-and-decision`
**Created**: 2026-12-11
**Status**: In progress (roadmap commits 21–26)
**Input**: "Given validated requirements, find matching exact variants with their evidence,
compare them deterministically and produce a transparent verdict."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Find candidates with their evidence (Priority: P1)

**Acceptance Scenarios**:

1. **Given** a ₹70,000 budget, **Then** variants priced within budget come first, variants up to
   10% over are kept but marked as a stretch, and variants with no checked price are kept but
   marked "price unknown".
2. **Given** a hard requirement (dedicated GPU, minimum RAM, operating system, avoided brand),
   **Then** variants that clearly fail it are excluded and the exclusion is counted.
3. **Given** a variant whose RAM or GPU is unknown, **Then** it is not excluded; the gap is listed.
4. **Given** conflicting or outdated evidence, **Then** each candidate lists those claims.

### User Story 2 - Compare against the requirements (Priority: P1)

**Acceptance Scenarios**:

1. **Given** two candidates, **Then** each requirement is marked met, not met or unknown per
   candidate, with the specification that decided it.
2. **Given** missing data, **Then** the requirement is "unknown", never "met".

### Edge Cases

- Empty catalogue or no candidates: the result says so and recommends nothing.
- Research never adds laptops, specifications or prices that are not in the catalogue.

## Requirements *(mandatory)*

- **FR-001**: Research is deterministic and uses only the catalogue and evidence ledger.
- **FR-002**: The Research Agent may summarise in words, but its candidates are exactly the
  research service's candidates.
- **FR-003**: Comparison results list advantages and disadvantages derived from specifications.

## Success Criteria *(mandatory)*

- **SC-001**: Budget, exclusion, missing-data and evidence tests pass on PostgreSQL.
