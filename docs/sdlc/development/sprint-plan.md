# Sprint Plan

> Maintained by QuorQ AI SDLC. Text between `sdlc:auto` markers is regenerated; anything outside them is yours and is kept.

<!-- sdlc:auto:start sprints -->
## Sprint 1: Sprint 1

Stand up organiser authentication: sign-up, sign-in, sign-out, protected organiser pages, and credential/session security hardening.

Capacity: 20 points · Committed: 19

| Key | Type | Title | Points | Role | Depends on |
|---|---|---|---|---|---|
| US-001 | Story | Organiser sign-up with email and password | 5 | backend-agent | — |
| US-002 | Story | Organiser sign-in | 3 | backend-agent | US-001 |
| US-003 | Story | Organiser sign-out and session end | 3 | backend-agent | US-002 |
| US-004 | Story | Protected access to organiser pages | 3 | backend-agent | US-001, US-003 |
| US-005 | Story | No password recovery (assumption) | 1 | frontend-agent | US-001 |
| US-024 | Story | Secure credentials and sessions | 3 | security-agent | US-001, US-002, US-003 |
| US-026 | Story | Free to use with excluded features (assumption) | 1 | frontend-agent | — |

## Sprint 2: Sprint 2

Deliver core event management: create events with timezone-aware validation, unique public links, edit and delete.

Capacity: 20 points · Committed: 18

| Key | Type | Title | Points | Role | Depends on |
|---|---|---|---|---|---|
| US-006 | Story | Create an event | 5 | backend-agent | US-004 |
| US-007 | Story | Per-event timezone for display and validation | 3 | backend-agent | US-006 |
| US-008 | Story | Unique hard-to-guess public link per event | 2 | backend-agent | US-006 |
| US-009 | Story | Edit my own event | 5 | backend-agent | US-006 |
| US-010 | Story | Delete my own event with confirmation | 3 | backend-agent | US-006 |

## Sprint 3: Sprint 3

Launch the organiser events list and the guest-facing experience: public event page, RSVP submission and updates, manual close.

Capacity: 20 points · Committed: 19

| Key | Type | Title | Points | Role | Depends on |
|---|---|---|---|---|---|
| US-011 | Story | My events list | 5 | backend-agent | US-006 |
| US-012 | Story | View public event page | 3 | frontend-agent | US-006, US-008 |
| US-013 | Story | Submit an RSVP | 5 | backend-agent | US-012 |
| US-014 | Story | Update an answer by re-using the same email | 3 | backend-agent | US-013 |
| US-016 | Story | Manually close and reopen RSVPs | 3 | backend-agent | US-013 |

## Sprint 4: Sprint 4

Enforce RSVP capacity and automatic closing, and deliver the guest list with filtering and CSV export.

Capacity: 20 points · Committed: 18

| Key | Type | Title | Points | Role | Depends on |
|---|---|---|---|---|---|
| US-015 | Story | Capacity enforcement | 5 | backend-agent | US-013 |
| US-017 | Story | Automatic RSVP closing after start time | 3 | backend-agent | US-007, US-016 |
| US-018 | Story | View an event's guest list | 5 | backend-agent | US-013 |
| US-019 | Story | Filter the guest list by response | 2 | frontend-agent | US-018 |
| US-020 | Story | Export a guest list as CSV | 3 | backend-agent | US-018 |

## Sprint 5: Sprint 5

Verify guest-data privacy, polish 360px responsiveness and page performance, and confirm out-of-scope boundaries.

Capacity: 20 points · Committed: 10

| Key | Type | Title | Points | Role | Depends on |
|---|---|---|---|---|---|
| US-021 | Story | Guest emails kept private (assumption) | 2 | security-agent | US-012, US-018 |
| US-022 | Story | Guest data retention and no consent/erasure workflow (assumption) | 1 | backend-agent | US-010, US-018 |
| US-023 | Story | Responsive web app usable at 360px | 5 | frontend-agent | US-006, US-012, US-018 |
| US-025 | Story | Public event page performance | 2 | devops-agent | US-012 |

## Unscheduled

_Nothing unscheduled._
<!-- sdlc:auto:end sprints -->
