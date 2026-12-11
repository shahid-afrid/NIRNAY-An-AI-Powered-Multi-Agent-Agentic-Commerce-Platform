# Feature Specification: User accounts and dashboard

**Feature Branch**: `001-user-accounts`
**Created**: 2026-12-11
**Status**: Implemented (roadmap commits 09–12)
**Input**: "Customers register, log in and see a private dashboard of their decisions, cart and orders."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Create an account (Priority: P1)

A student registers with name, email and password so that their requirements and receipts are
saved.

**Why this priority**: every private feature (receipts, cart, orders) needs an owner.

**Independent Test**: register through the API and the page; the user exists with a hashed
password.

**Acceptance Scenarios**:

1. **Given** a new email, **When** the form is submitted with a valid password, **Then** the
   account is created and the customer is signed in.
2. **Given** an email that already exists in any letter case, **When** registering, **Then** the
   customer sees "An account with this email already exists."
3. **Given** a password without digits or shorter than 8 characters, **Then** the field shows
   the rule that failed.

### User Story 2 - Log in and out (Priority: P1)

**Acceptance Scenarios**:

1. **Given** correct credentials, **Then** an access token is issued and the dashboard opens.
2. **Given** a wrong password or unknown email, **Then** the same message is shown for both.
3. **Given** an expired or tampered token, **Then** the customer is treated as signed out.

### User Story 3 - Private dashboard (Priority: P2)

**Acceptance Scenarios**:

1. **Given** a new account, **Then** the dashboard shows zero receipts, cart items and orders,
   each with a plain explanation of what will appear there.
2. **Given** another customer's orders exist, **Then** they are never counted.
3. **Given** a signed-out visitor opens `/dashboard`, **Then** they are sent to log in.

### Edge Cases

- Two registrations with the same email at the same moment: one succeeds, the other gets 409.
- Backend unreachable: pages show "Cannot reach the NIRNAY server" instead of failing silently.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Emails are stored lower-case and are unique.
- **FR-002**: Passwords are hashed with bcrypt and never returned by any endpoint.
- **FR-003**: Access tokens are signed JWTs that expire after `ACCESS_TOKEN_EXPIRE_MINUTES`.
- **FR-004**: Protected endpoints return 401 with a consistent error body without a valid token.
- **FR-005**: Dashboard counts come only from the signed-in user's rows.

### Key Entities

- **User**: email, full name, password hash, active flag.
- **UserProfile**: customer type and city, filled in later by the requirement flow.

## Success Criteria *(mandatory)*

- **SC-001**: Registration, login, `/auth/me` and dashboard summary are covered by API tests on
  PostgreSQL.
- **SC-002**: Login, logout, field errors, rejected tokens and the protected route are covered by
  frontend interaction tests.

## Assumptions

- Logout is client-side (the token is discarded); server-side revocation is not needed yet.
