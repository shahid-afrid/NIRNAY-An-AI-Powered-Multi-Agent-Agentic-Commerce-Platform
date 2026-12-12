# Feature Specification: Understanding what the customer needs

**Feature Branch**: `003-customer-intent`
**Created**: 2026-12-11
**Status**: In progress (roadmap commits 17–20)
**Input**: "A customer describes their needs in their own words; NIRNAY turns that into structured
requirements, asks only what it must, and lets the customer correct the result."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Describe needs in plain words (Priority: P1)

"I am a CSE student. I need a laptop under ₹70,000 for coding, machine learning basics, and
everyday college work."

**Acceptance Scenarios**:

1. **Given** that message, **Then** the requirements show customer type CS student, budget
   ₹70,000, main use programming, secondary uses machine learning and college work, ML workload
   "learning basics", and GPU need **unknown** (not assumed).
2. **Given** a message with no budget, **Then** the budget stays empty and the customer is asked
   how much they want to spend.
3. **Given** the model returns a budget the customer never wrote, **Then** it is discarded and the
   customer is asked.

### User Story 2 - Answer follow-up questions (Priority: P1)

**Acceptance Scenarios**:

1. **Given** an open session, **When** the customer answers "65k", **Then** the budget is added and
   earlier answers are kept.
2. **Given** another customer's session id, **Then** the request is refused as not found.

### User Story 3 - Correct the requirements (Priority: P2)

**Acceptance Scenarios**:

1. **Given** extracted requirements, **When** the customer edits a field, **Then** the edit is
   stored as a new snapshot marked as the customer's own.

### Edge Cases

- Gemini not configured: the API answers 503 `ai_unavailable` and says so; no requirements are made up.
- Gemini times out or returns invalid JSON twice: 502 `ai_unavailable`.

## Requirements *(mandatory)*

- **FR-001**: Essentials are budget and main use; everything else may stay unknown.
- **FR-002**: At most three follow-up questions per turn.
- **FR-003**: Every snapshot stores the raw message, the validated requirements, the questions,
  completeness and the prompt version.

### Key Entities

- **ShoppingSession**: one conversation, owned by one user.
- **CustomerRequirement**: a snapshot of requirements from the agent or from a customer edit.

## Success Criteria *(mandatory)*

- **SC-001**: Agent logic is tested with a scripted model (offline); API tests cover sessions,
  ownership and AI failures.

## Assumptions

- Live Gemini quality is checked manually with a real key; automated tests do not call Google.
