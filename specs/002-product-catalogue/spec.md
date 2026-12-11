# Feature Specification: Laptop catalogue and evidence ledger

**Feature Branch**: `002-product-catalogue`
**Created**: 2026-12-11
**Status**: In progress (roadmap commits 13–16)
**Input**: "Store exact laptop configurations with their specifications, prices and the evidence
behind every claim, so recommendations can be traced to sources."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Exact variants, not product families (Priority: P1)

A customer comparing "IdeaPad Slim 5" needs to know which configuration (8 GB or 16 GB RAM,
512 GB or 1 TB) is being discussed, because they are different purchases.

**Acceptance Scenarios**:

1. **Given** one model sold in two configurations, **Then** each is a separate variant with its
   own SKU, specifications and price.
2. **Given** a specification is unknown, **Then** it is stored as empty and listed in
   `missing_specs`; nothing is guessed.
3. **Given** an impossible value (1000 GB RAM, 9 kg), **Then** it is rejected by validation and
   by the database.

### User Story 2 - Browse and filter the catalogue (Priority: P1)

**Acceptance Scenarios**:

1. **Given** a budget and minimum RAM, **When** filtering, **Then** only matching variants are
   returned, paginated, with the total count.
2. **Given** a variant id, **Then** its exact record, product family and evidence are returned.

### User Story 3 - Every claim has evidence (Priority: P1)

**Acceptance Scenarios**:

1. **Given** a specification, **Then** an evidence record names the source, retrieval time and
   status (verified, partially verified, conflicting, unverified, outdated).
2. **Given** two sources disagree on RAM, **Then** both are kept and marked conflicting; the
   system does not pick one silently.
3. **Given** a price older than the freshness window, **Then** it is reported as outdated.

### Edge Cases

- A product added from a single source with no URL: allowed, marked unverified, URL left empty.
- Seed data never contains invented prices; where no price source was checked, price is empty.

## Requirements *(mandatory)*

- **FR-001**: Variants store processor, cores, RAM (size, type, upgradeability), storage, GPU and
  VRAM, display (size, resolution, refresh, panel), battery, weight, OS, price, merchant,
  availability, image and last verified time.
- **FR-002**: Price observations are kept as history (`product_prices`), newest first.
- **FR-003**: Each variant has a data status: complete, incomplete or unverified.
- **FR-004**: Catalogue APIs support filtering, pagination and exact variant lookup.

### Key Entities

- **Product**: brand, family, model.
- **ProductVariant**: one purchasable configuration.
- **ProductPrice**: a price seen at a merchant at a time.
- **ProductEvidence**: one claim, its value, source and status.

## Success Criteria *(mandatory)*

- **SC-001**: Validation and constraint tests run on PostgreSQL.
- **SC-002**: Every seeded variant has evidence for each non-empty key specification.
