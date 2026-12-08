# Traceability Matrix

> Maintained by QuorQ AI SDLC. Text between `sdlc:auto` markers is regenerated; anything outside them is yours and is kept.

<!-- sdlc:auto:start legend -->
Built from recorded links, not written by a model: requirement key → plan item (`source_stable_key`) → development ticket (`stable_key`) → the ticket's test steps → the last live deployment that started after the work finished. **AC tests** counts the story's acceptance criteria that have a test case, and those whose test cases all passed in the latest finished E2E run. **Tests** counts the tests written for the story, and **Result** how many last passed, how many failed and when, as of this page's generation; the Documentation tab shows them live.
<!-- sdlc:auto:end legend -->

<!-- sdlc:auto:start matrix -->
| Requirement | Epic | Title | Plan items | Sprint | Design | Code | Commits | Ticket | Test step | Tests | Result | AC tests | Deployed |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| US-001 | EPIC-001 | Organiser sign-up with email and password | US-001 | 1 | POST /auth/sign-up, backend, database, frontend, organisers, sessions | backend/app/errors.py, backend/app/main.py, backend/app/routers/sign_up.py, backend/app/schemas.py, backend/tests/integration/test_auth.py +24 more | 4f0c1d1 | delivered | succeeded | 0 | No tests | 0/4 tested · 0/4 passing | 72e5bad793d6 |
| US-002 | EPIC-001 | Organiser sign-in | US-002 | 1 | POST /auth/sign-in, backend, frontend, organisers, sessions | backend/app/errors.py, backend/app/main.py, backend/app/routers/auth.py, backend/app/schemas.py, backend/tests/integration/test_auth.py | 62cfb98 | delivered | succeeded | 0 | No tests | 0/2 tested · 0/2 passing | 72e5bad793d6 |
| US-003 | EPIC-001 | Organiser sign-out and session end | US-003 | 1 | POST /auth/sign-out, backend, frontend, sessions | backend/app/errors.py, backend/app/routers/auth.py, backend/app/schemas.py, backend/tests/integration/test_auth.py, backend/tests/integration/test_us003_sign_out.py | 6bd63a0 | delivered | succeeded | 0 | No tests | 0/3 tested · 0/3 passing | 72e5bad793d6 |
| US-004 | EPIC-001 | Protected access to organiser pages | US-004 | 1 | GET /me, backend, organisers, sessions | backend/app/main.py, backend/app/routers/me.py, backend/app/schemas.py, backend/tests/integration/test_auth.py | e9f0cc2 | delivered | succeeded | 0 | No tests | 0/2 tested · 0/2 passing | 72e5bad793d6 |
| US-005 | EPIC-001 | No password recovery (assumption) | US-005 | 1 | frontend | backend/tests/integration/test_us005_no_password_recovery.py, frontend/src/screens/SignIn.test.tsx, frontend/src/screens/SignIn.tsx | 7ef6b7a | delivered | succeeded | 0 | No tests | 0/2 tested · 0/2 passing | 72e5bad793d6 |
| US-006 | EPIC-002 | Create an event | US-006 | 2 | POST /events, backend, database, events, frontend | — | — | not started | not run | 0 | No tests | 0/5 tested · 0/5 passing | — |
| US-007 | EPIC-002 | Per-event timezone for display and validation | US-007 | 2 | POST /events, PUT /events/{id}, backend, database, events | — | — | not started | not run | 0 | No tests | 0/2 tested · 0/2 passing | — |
| US-008 | EPIC-002 | Unique hard-to-guess public link per event | US-008 | 2 | GET /events/{id}, backend, events, frontend | — | — | not started | not run | 0 | No tests | 0/2 tested · 0/2 passing | — |
| US-009 | EPIC-002 | Edit my own event | US-009 | 2 | PUT /events/{id}, backend, events, frontend | — | — | not started | not run | 0 | No tests | 0/3 tested · 0/3 passing | — |
| US-010 | EPIC-002 | Delete my own event with confirmation | US-010 | 2 | DELETE /events/{id}, backend, database, events, frontend, rsvps | — | — | not started | not run | 0 | No tests | 0/4 tested · 0/4 passing | — |
| US-011 | EPIC-002 | My events list | US-011 | 3 | GET /events, backend, events, frontend, rsvps | — | — | not started | not run | 0 | No tests | 0/3 tested · 0/3 passing | — |
| US-012 | EPIC-003 | View public event page | US-012 | 3 | GET /public/events/{link_token}, backend, events, frontend | — | — | not started | not run | 0 | No tests | 0/3 tested · 0/3 passing | — |
| US-013 | EPIC-003 | Submit an RSVP | US-013 | 3 | POST /public/events/{link_token}/rsvp, backend, database, frontend, rsvps | — | — | not started | not run | 0 | No tests | 0/4 tested · 0/4 passing | — |
| US-014 | EPIC-003 | Update an answer by re-using the same email | US-014 | 3 | POST /public/events/{link_token}/rsvp, backend, rsvps | — | — | not started | not run | 0 | No tests | 0/2 tested · 0/2 passing | — |
| US-015 | EPIC-003 | Capacity enforcement | US-015 | 4 | POST /public/events/{link_token}/rsvp, backend, events, rsvps | — | — | not started | not run | 0 | No tests | 0/4 tested · 0/4 passing | — |
| US-016 | EPIC-003 | Manually close and reopen RSVPs | US-016 | 3 | POST /events/{id}/close, backend, events, frontend | — | — | not started | not run | 0 | No tests | 0/2 tested · 0/2 passing | — |
| US-017 | EPIC-003 | Automatic RSVP closing after start time | US-017 | 4 | GET /public/events/{link_token}, POST /public/events/{link_token}/rsvp, backend, events, frontend | — | — | not started | not run | 0 | No tests | 0/2 tested · 0/2 passing | — |
| US-018 | EPIC-004 | View an event's guest list | US-018 | 4 | GET /events/{id}/rsvps, backend, events, frontend, rsvps | — | — | not started | not run | 0 | No tests | 0/3 tested · 0/3 passing | — |
| US-019 | EPIC-004 | Filter the guest list by response | US-019 | 4 | GET /events/{id}/rsvps, frontend, rsvps | — | — | not started | not run | 0 | No tests | 0/2 tested · 0/2 passing | — |
| US-020 | EPIC-004 | Export a guest list as CSV | US-020 | 4 | GET /events/{id}/rsvps.csv, backend, rsvps | — | — | not started | not run | 0 | No tests | 0/2 tested · 0/2 passing | — |
| US-021 | EPIC-004 | Guest emails kept private (assumption) | US-021 | 5 | GET /events/{id}/rsvps, GET /public/events/{link_token}, backend, frontend, rsvps | — | — | not started | not run | 0 | No tests | 0/2 tested · 0/2 passing | — |
| US-022 | EPIC-004 | Guest data retention and no consent/erasure workflow (assumption) | US-022 | 5 | DELETE /events/{id}, backend, database, events, rsvps | — | — | not started | not run | 0 | No tests | 0/3 tested · 0/3 passing | — |
| US-023 | EPIC-005 | Responsive web app usable at 360px | US-023 | 5 | frontend | — | — | not started | not run | 0 | No tests | 0/2 tested · 0/2 passing | — |
| US-024 | EPIC-005 | Secure credentials and sessions | US-024 | 1 | POST /auth/sign-in, POST /auth/sign-up, backend, database, organisers, sessions | backend/alembic/versions/0002_sessions.py, backend/alembic/versions/0003_sessions_cascade.py, backend/app/auth.py, backend/app/models.py, backend/app/routers/__init__.py +8 more | a8fa312 | delivered | failed | 0 | No tests | 0/2 tested · 0/2 passing | 72e5bad793d6 |
| US-025 | EPIC-005 | Public event page performance | US-025 | 5 | GET /public/events/{link_token}, backend, frontend | — | — | not started | not run | 0 | No tests | 0/1 tested · 0/1 passing | — |
| US-026 | EPIC-005 | Free to use with excluded features (assumption) | US-026 | 1 | frontend | backend/tests/integration/test_us026_free_product.py | f3c2f67 | delivered | succeeded | 0 | No tests | 0/2 tested · 0/2 passing | 72e5bad793d6 |
<!-- sdlc:auto:end matrix -->
