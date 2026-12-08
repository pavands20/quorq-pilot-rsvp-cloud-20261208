# Product Requirements

> Maintained by QuorQ AI SDLC. Text between `sdlc:auto` markers is regenerated; anything outside them is yours and is kept.

<!-- sdlc:auto:start narrative -->
## Summary

### REQ-STACK · approved · source: requirements:tech-stack

Technology stack approved by the product owner for the demo build: FastAPI backend, React (TypeScript) frontend, PostgreSQL database, hosted on AWS.

- Backend: FastAPI 0.115 -- expresses field-limit validation (title 120, description 2000, capacity 1-1000, extras 0-5) at the edge with clear error messages; handles session-based organiser auth and CSV generation without extra machinery.
- Cloud: AWS -- small container/instance for the backend, static hosting for the React build, managed PostgreSQL (RDS); demo-scale traffic needs no exotic scaling to meet the under-2-second load goal.
- Database: PostgreSQL 16 -- relational constraints enforce one RSVP per email per event (re-answer updates, not duplicates), cascade delete of RSVPs when an event is deleted, and correct Yes-plus-extras capacity counting under concurrent RSVPs.
- Frontend: React 19 (TypeScript) -- shared component model for the public RSVP form and organiser screens (events list, guest list) down to 360px; TypeScript catches RSVP-rule mistakes (extras only for Yes, future-date checks) before a guest sees them.
Instruction: design against exactly this stack; do not substitute.

### REQ-SERVICES · approved · source: requirements:purpose-and-users

Defines the product's purpose and its two user roles.

Purpose: small organisers (clubs, teams, friends) need a simple way to publish an event and collect RSVPs without guests creating an account; organiser shares a link, guests answer in under a minute, organiser sees who is coming at a glance.
Users:
- Organiser: signs up with email and password, creates and manages their own events, sees guest lists of their own events only.
- Guest: opens a shared event link and answers the RSVP; no account, no login.

### REQ-SCOPE · approved · source: requirements:scope

Defines what is in scope for delivery (lightweight scope, requirements v1) and what is explicitly excluded.

In scope: organiser sign-up/sign-in/sign-out; create event (title, description, future date/time, location, capacity); per-event organiser-chosen timezone for display and future-date checks; unique hard-to-guess public link per event; public event page; guest RSVP form (name, email, Yes/No/Maybe, 0-5 extra guests); update answer by re-using same email; edit/delete own event (delete with confirmation, cascades RSVPs); own-events list (upcoming first then past) with Yes/No/Maybe counts; organiser sees/manages only own events and guest lists; guest list view (name, email, response, extra guests, answer time); guest emails kept private from public page; free to use, no payments/tickets; no organiser password reset; guest RSVPs accepted without email verification; public page hides attendee names and headcount; no guest consent/export/erasure workflow.
Out of scope: sending any email (invitations, reminders, confirmations, password reset); payments and ticketing; teams/multiple organisers per event, recurring events, calendar integrations.

### REQ-FEAT-ACCOUNTS · approved · source: requirements:Sign-in & accounts

Organiser account creation, sign-in, sign-out and session-protected access, with no password recovery since email is out of scope.

- Create organiser account: sign up with email + password (min 8 chars); refused with clear message if email already registered, email format invalid, or password too short; otherwise account created and organiser signed in.
- Organiser sign-in: correct email+password starts a session and lands on events list; wrong credentials refused with a generic message that does not reveal whether the email exists.
- Sign out and end session: signing out ends the session and returns to sign-in; afterwards organiser pages require signing in again.
- Protected organiser pages: reachable only with a valid session; signed-out visitors refused and redirected to sign in; a signed-in organiser can reach only their own events, guest lists and actions.
- No password recovery: because sending email is out of scope, no password-reset/recovery flow is offered; organiser is told a forgotten password cannot be recovered and the original password is the only way back in.

### REQ-FEAT-EVENTS · approved · source: requirements:Managing events

Creating, editing, deleting and listing events, each with a per-event timezone and a unique hard-to-guess public link, restricted to the owning organiser.

- Create an event: required title (max 120), required location (max 200), required future date/start time, chosen timezone, optional description (max 2000) and capacity (whole number 1-1000); missing required fields, non-future start time, out-of-range capacity or over-length field each produce a clear message and no event is created.
- Per-event timezone: display of date/start time, future-date check and auto-closing check all evaluated against the event's chosen timezone.
- Unique public link: each event gets a unique, hard-to-guess public link, visible/copyable by the organiser; identifier long/random enough not to be guessable or enumerable.
- Edit own event: organiser can change any field with the same validation rules as creation; valid changes are saved and reflected on the public page and lists; invalid changes rejected with previous value kept; another organiser's event cannot be viewed or edited.
- Delete own event: requires confirmation; confirming permanently removes the event and all its RSVPs and the public link stops resolving; cancelling leaves everything unchanged; another organiser's event cannot be deleted.
- My events list: shows only the organiser's own events, upcoming first then past, each with date, title and Yes/No/Maybe counts; empty state invites creating the first event when there are none.

### REQ-FEAT-PUBLIC-RSVP · approved · source: requirements:Public page & RSVP

The public event page and guest RSVP flow, including answer updates by email, capacity enforcement, and manual/automatic closing of RSVPs.

- View public event page: shows title, date, start time (event timezone), location, description, plus the RSVP form; a link matching no event (including a deleted one) shows 'event not found' with no event details.
- Submit an RSVP: name (required), valid-format email (required), response Yes/No/Maybe, and for Yes 0-5 extra guests; recorded with answer time and a confirmation shown; missing/badly formatted fields or extras outside 0-5 are refused with a clear message; extras treated as zero for No/Maybe.
- Update answer by email: re-answering with an email already used updates the prior answer (not a duplicate) and the answer time reflects the update; a new email creates a new RSVP.
- Capacity enforcement: when Yes answers plus their extra guests reach capacity, new Yes answers are refused with 'This event is full'; No/Maybe still accepted; events with no capacity never refuse Yes; a Yes changing to No/Maybe frees headcount for a later Yes.
- Close and reopen RSVPs: organiser can close RSVPs (public page shows 'RSVPs are closed', no new/updated answers accepted) and reopen while the start time has not passed.
- Automatic closing after start: once start time (in event timezone) has passed, public page shows 'RSVPs are closed' and submissions/updates are refused.

### REQ-FEAT-GUESTLIST · approved · source: requirements:Guest list & export

Organiser-only guest list viewing, filtering by response, and CSV export, keeping guest emails private from the public.

- View guest list: organiser sees each guest's name, email, response, extra guests and answer time for events they own, plus a total headcount (Yes answers plus extras); no-RSVP events show an empty state and zero headcount; another organiser's guest list cannot be viewed.
- Filter guest list by response: filter to Yes, No or Maybe only, and clear the filter to see all responders again.
- Export guest list as CSV: downloads one event's guest list (name, email, response, extra guests, answer time); an event with no RSVPs produces a CSV with header row only.

### NFR-001 · approved · source: requirements:NFR-001

Performance: public event page must load quickly.

A valid public event page loads in under 2 seconds under normal demo conditions.

### NFR-002 · approved · source: requirements:NFR-002

Scalability: built for demo-scale traffic only.

Built for tens of organisers and modest traffic; no requirement to handle large production load.

### NFR-003 · approved · source: requirements:NFR-003

Security: organiser passwords stored hashed.

Organiser passwords are kept only as a salted hash and are never stored or shown in plain text.

### NFR-004 · approved · source: requirements:NFR-004

Security: sessions expire and can be ended.

A session that has expired through inactivity, been ended by signing out, or belongs to a removed account is rejected; access to organiser pages is refused, so no one on the same browser can reach the organiser's events afterwards.

### NFR-005 · approved · source: requirements:NFR-005

Security: event public links cannot be guessed.

Each event's public link is distinct and uses an identifier long and random enough that it cannot feasibly be guessed or enumerated, so unrelated people cannot stumble onto an event.

### NFR-006 · approved · source: requirements:NFR-006

Security: organisers see only their own data.

An organiser can only view and manage their own events, guest lists and actions; any attempt to reach another organiser's event or guest list is refused.

### NFR-007 · approved · source: requirements:NFR-007

Privacy: guest details hidden from the public page.

The public event page never shows guest names, guest emails or any headcount; guest emails are visible only to the event's own organiser through the guest list and CSV export.

### NFR-008 · approved · source: requirements:NFR-008

Usability: usable on a 360px-wide phone viewport.

The public event page, RSVP form and organiser pages render usably on a 360px-wide viewport, with all content and controls readable and operable without horizontal scrolling.

### NFR-009 · approved · source: requirements:NFR-009

Usability: every refused input shows a clear, specific message.

Examples: password too short, email already registered, non-future start time, capacity outside 1-1000, an over-length field, or a full event.

### NFR-010 · approved · source: requirements:NFR-010

Privacy (accepted risk): no guest consent, export or erasure workflow.

Guest name and email are retained until the organiser deletes the event or their account, at which point related RSVP data is removed. No guest-facing consent banner, data-export or erasure workflow is provided, and no specific regional regime such as GDPR is targeted beyond keeping emails visible only to the organiser.

### NFR-011 · approved · source: requirements:NFR-011

Security (accepted risk): RSVPs are not verified.

Guest RSVPs are accepted without any email ownership or confirmation check, so anyone with the link can submit any name and email and update an answer by re-using an email, consistent with the under-a-minute, no-account goal.

### NFR-012 · approved · source: requirements:NFR-012

Availability (accepted risk): no password recovery.

Because sending email is out of scope, there is no password-reset or recovery flow; an organiser who forgets their password can only regain access by knowing the original password.
<!-- sdlc:auto:end narrative -->

<!-- sdlc:auto:start summary -->
**Requirements version:** v1  
**Delivery scope:** lightweight  
**Approved:** 2026-12-08

**Capabilities in scope:** Organiser sign-up, sign-in, sign-out (email + password, duplicate refused), Create an event (title, description, future date/time, location, capacity), Per-event organiser-chosen timezone for display and future-date checks, Unique, hard-to-guess public link per event, Public event page showing event details, Guest RSVP form (name, email, Yes/No/Maybe, 0-5 extra guests), Update an existing answer by re-using the same email, Edit any field of one's own event, Delete own event with confirmation (also removes its RSVPs), Own-events list, upcoming first then past, with Yes/No/Maybe counts, Organiser sees and manages only their own events and guest lists, Guest list view (name, email, response, extra guests, answer time), Guest emails kept private from the public page, Free to use, no payments or tickets, No organiser password reset or recovery, Guest RSVPs accepted without email verification, Public page hides attendee names and headcount from guests, No guest consent, data-export or erasure workflow

**Approved technology stack:**

| Layer | Choice | Rationale |
|---|---|---|
| backend | FastAPI | Your document specifies FastAPI, and it suits this product well. The whole app is a set of clear rules over events and RSVPs — future-date validation, capacity math (Yes answers plus extra guests), auto-closing once start time passes, duplicate-email updates — and FastAPI's request validation expresses exactly those field limits (title 120, description 2000, capacity 1-1000, extras 0-5) at the edge, returning the clear error messages your non-functional requirements ask for. It handles session-based organiser auth and CSV generation without extra machinery. |
| cloud | AWS | AWS is the available option and comfortably covers a demo-scale RSVP app: a small container or instance for the FastAPI backend, static hosting for the React build, and a managed PostgreSQL (RDS) you don't have to patch yourself. With tens of organisers and modest traffic there's no scaling problem to solve, and the hard-to-guess public links are served as ordinary pages, so a standard small setup meets your under-2-second load goal without anything exotic. |
| database | PostgreSQL | Your document names PostgreSQL, and it's the right fit. Your data is a handful of related tables — organisers, their events, and the RSVPs per event — and the rules depend on relationships and constraints: one answer per email per event (so re-answering updates rather than duplicates), deleting an event removing its RSVPs, and counting Yes-plus-extras against capacity. A relational database enforces the unique-email-per-event rule and the cascade delete for you, so the capacity and no-duplicate behaviour stays correct even under concurrent RSVPs. |
| frontend | React | Your document names React with TypeScript, and it fits what you're building: a public event page and RSVP form that must work cleanly down to a 360px phone, plus organiser screens for the events list and guest list. React's component model lets the same form, filters and counts be built once and reused across both audiences, and TypeScript catches mistakes in the RSVP rules (extra guests only for Yes, future-date checks) before a guest ever hits them. |
<!-- sdlc:auto:end summary -->

<!-- sdlc:auto:start epics -->
## EPIC-001: Organiser Accounts & Authentication

Organisers create an account with email and password, sign in and out, and reach their management pages only when signed in. Passwords are stored hashed and sessions can be ended by signing out. Because sending email is out of scope, there is no password reset or recovery: a forgotten password cannot be recovered.

### US-001: Organiser sign-up with email and password

**Priority:** critical

> As a prospective organiser, I want to create an account with my email and a password, so that I can publish events and manage their guest lists.

| ID | Given | When | Then |
|---|---|---|---|
| AC-001 | I am on the sign-up page and no account exists for my email | I submit a valid email and a password of at least 8 characters | my account is created, my password is stored only in hashed form, and I am signed in |
| AC-002 | I am on the sign-up page | I submit a password shorter than 8 characters | the account is not created and I see a clear message that the password must be at least 8 characters |
| AC-003 | an account already exists for the email I enter | I submit the sign-up form with that email | the account is not created and I see a clear message that the email is already registered |
| AC-004 | I am on the sign-up page | I submit an invalid email format | the account is not created and I see a clear message that a valid email is required |

### US-002: Organiser sign-in

**Priority:** critical

> As a registered organiser, I want to sign in with my email and password, so that I can reach and manage my own events.

| ID | Given | When | Then |
|---|---|---|---|
| AC-005 | I have a registered account | I sign in with my correct email and password | a session is started and I am taken to my events list |
| AC-006 | I am on the sign-in page | I submit an email and password that do not match a registered account | I am not signed in and I see a clear message that the credentials are incorrect, without revealing whether the email exists |

### US-003: Organiser sign-out and session end

**Priority:** high

> As a signed-in organiser, I want to sign out, so that my session ends and no one using the same browser can reach my events.

| ID | Given | When | Then |
|---|---|---|---|
| AC-007 | I am signed in | I choose to sign out | my session ends and I am returned to the sign-in page |
| AC-008 | I have signed out | I try to open an organiser page | I am not granted access and am prompted to sign in again |
| AC-009 | I have been inactive beyond the configured session lifetime | I try to open an organiser page | my expired session is rejected and I am prompted to sign in again |

### US-004: Protected access to organiser pages

**Priority:** critical

> As a system owner, I want organiser pages to be reachable only with a valid session, so that signed-out visitors cannot view or manage any events.

| ID | Given | When | Then |
|---|---|---|---|
| AC-010 | I am not signed in | I try to open any organiser management page or action | I am refused access and redirected to sign in |
| AC-011 | I am signed in as one organiser | I try to access another organiser's event, guest list or action | access is refused and I see only my own data |

### US-005: No password recovery (assumption)

**Priority:** low

> As a organiser, I want to understand that a forgotten password cannot be recovered, so that I keep my password safe and do not expect a reset email.

| ID | Given | When | Then |
|---|---|---|---|
| AC-012 | sending email is out of scope for this version | I forget my password | no password-reset or recovery flow is offered and this limitation is stated to the organiser |
| AC-013 | the no-recovery assumption applies | the product is delivered | the only way to regain access is to know the original password, as password reset via email is excluded from scope |

## EPIC-002: Event Creation, Editing, Deletion & Listing

Organisers create events with title, optional description, a required future date/start time, a required location and optional capacity, each with an organiser-chosen timezone used for display and validation. Each event receives a unique, hard-to-guess public link. Organisers can edit any field of their own events, delete them with confirmation (which also removes their RSVPs), and view a list of their own events ordered upcoming first then past with Yes/No/Maybe counts. Organisers can only see and manage their own events.

### US-006: Create an event

**Priority:** critical

> As a signed-in organiser, I want to create an event with its key details, so that I can publish it and collect RSVPs.

| ID | Given | When | Then |
|---|---|---|---|
| AC-014 | I am signed in on the create-event form | I submit a title (max 120 characters), a required location (max 200 characters), a required date and start time, a chosen timezone, and optionally a description (max 2000 characters) and capacity | the event is created, assigned a unique hard-to-guess public link, and owned by me |
| AC-015 | I am creating an event | I leave the title, location, date/start time or timezone empty | the event is not created and I see a clear message for each required field that is missing |
| AC-016 | I am creating an event | I enter a date/start time that is not in the future relative to the chosen timezone | the event is not created and I see a clear message that the start time must be in the future |
| AC-017 | I am creating an event | I enter a capacity that is not a whole number between 1 and 1000 | the event is not created and I see a clear message that capacity must be a whole number from 1 to 1000 |
| AC-018 | I am creating an event | I enter a title over 120, location over 200, or description over 2000 characters | the event is not created and I see a clear message for the field that exceeds its limit |

### US-007: Per-event timezone for display and validation

**Priority:** high

> As a organiser, I want each event to carry a timezone I choose, so that its times are shown consistently and future/closing checks are evaluated against it.

| ID | Given | When | Then |
|---|---|---|---|
| AC-019 | I set a timezone when creating or editing an event | the event page is viewed by me or any guest | the event date and start time are displayed in that chosen timezone |
| AC-020 | an event has a chosen timezone | the system checks that the start time is in the future or whether RSVPs should auto-close | both checks are evaluated against that event's timezone |

### US-008: Unique hard-to-guess public link per event

**Priority:** high

> As a organiser, I want each event to get a unique link that is hard to guess, so that I can share it while unrelated people cannot stumble onto my event.

| ID | Given | When | Then |
|---|---|---|---|
| AC-021 | an event has been created | I view the event in my management pages | I can see and copy its unique public link |
| AC-022 | two events exist | their public links are generated | each link is distinct and uses an identifier long and random enough that it cannot be feasibly guessed or enumerated |

### US-009: Edit my own event

**Priority:** high

> As a organiser, I want to change any field of an event I own, so that I can correct details or update plans.

| ID | Given | When | Then |
|---|---|---|---|
| AC-023 | I own an event | I edit any field and save with valid values | the changes are stored and shown on the public event page and in my lists |
| AC-024 | I am editing my event | I enter a value that breaks a field rule (e.g. empty required field, start time not in the future, capacity out of 1-1000, a length over its limit) | the change is rejected with a clear message and the previous valid value is kept |
| AC-025 | I am signed in | I attempt to edit an event owned by another organiser | the action is refused and I cannot view or change it |

### US-010: Delete my own event with confirmation

**Priority:** high

> As a organiser, I want to delete an event I own after confirming, so that I can remove an event and its guest data when it is no longer needed.

| ID | Given | When | Then |
|---|---|---|---|
| AC-026 | I own an event | I choose to delete it | I am asked to confirm before anything is removed |
| AC-027 | I am asked to confirm deletion | I confirm | the event and all of its RSVPs are permanently removed and its public link no longer resolves |
| AC-028 | I am asked to confirm deletion | I cancel | the event and its RSVPs are left unchanged |
| AC-029 | I am signed in | I attempt to delete an event owned by another organiser | the action is refused |

### US-011: My events list

**Priority:** high

> As a organiser, I want to see a list of my own events with RSVP counts, so that I can see at a glance what is coming up and how people answered.

| ID | Given | When | Then |
|---|---|---|---|
| AC-030 | I am signed in and own one or more events | I open my events list | I see only my own events, with each event's date, title and counts of Yes, No and Maybe answers |
| AC-031 | I have both upcoming and past events | I view my events list | upcoming events are shown first and past events after them |
| AC-032 | I am signed in with no events | I open my events list | I see an empty state inviting me to create my first event |

## EPIC-003: Public Event Page, RSVP Capture, Capacity & Closing

Anyone with an event's link sees the event details and an RSVP form taking name, valid email, response (Yes/No/Maybe) and extra guests (0-5, Yes only). Re-answering with the same email updates that email's prior answer. When Yes answers plus extra guests reach capacity, further Yes answers are refused with 'This event is full' while No/Maybe are still accepted. Organisers can manually close/reopen RSVPs and RSVPs auto-close once the start time passes; a closed event shows 'RSVPs are closed'. The public page never shows attendee names, headcount or guest emails. RSVPs are not verified.

### US-012: View public event page

**Priority:** critical

> As a guest with the link, I want to see the event details, so that I know what, when and where the event is before I respond.

| ID | Given | When | Then |
|---|---|---|---|
| AC-033 | I have a valid event link | I open it | I see the event title, date, start time (in the event's timezone), location and description, plus the RSVP form |
| AC-034 | I open a valid event link | the page loads | no attendee names, no headcount and no guest emails are shown to me |
| AC-035 | I open a link that does not match any event (including a deleted event) | the page tries to load | I see a clear 'event not found' message and no event details |

### US-013: Submit an RSVP

**Priority:** critical

> As a guest with the link, I want to RSVP quickly without an account, so that I can tell the organiser whether I am coming in under a minute.

| ID | Given | When | Then |
|---|---|---|---|
| AC-036 | RSVPs are open for the event | I submit my name, a valid-format email, a response of Yes, No or Maybe, and (for Yes) between 0 and 5 extra guests | my response is recorded with the time of answer and I see a confirmation |
| AC-037 | I am filling in the RSVP form | I leave name or email empty, or enter an email that is not a valid format | the RSVP is not recorded and I see a clear message for the field at fault |
| AC-038 | I choose No or Maybe | I submit the form | any extra-guests value is ignored and treated as zero, as extra guests apply only to Yes |
| AC-039 | I choose Yes | I enter extra guests outside the 0-5 range | the RSVP is not recorded and I see a clear message that extra guests must be between 0 and 5 |

### US-014: Update an answer by re-using the same email

**Priority:** high

> As a guest, I want re-answering with the same email to update my previous answer, so that I can change my mind without creating a duplicate entry.

| ID | Given | When | Then |
|---|---|---|---|
| AC-040 | I have already RSVP'd to an event with a given email | I submit the form again for that event with the same email | my previous answer for that email is updated rather than a second entry being added, and the answer time reflects the update |
| AC-041 | I RSVP with an email not used before on this event | I submit the form | a new RSVP entry is created for that email |

### US-015: Capacity enforcement

**Priority:** high

> As a organiser, I want Yes answers to stop once capacity is reached, so that I never accept more attendees than my event can hold.

| ID | Given | When | Then |
|---|---|---|---|
| AC-042 | an event has a capacity and the total of Yes answers plus their extra guests has reached that capacity | a guest tries to submit a new Yes answer | the Yes answer is refused and the guest sees 'This event is full' |
| AC-043 | an event is at capacity | a guest submits a No or Maybe answer | the answer is accepted |
| AC-044 | an event has no capacity set | guests submit Yes answers | Yes answers are never refused for capacity reasons |
| AC-045 | a guest who previously answered Yes is counted toward a full event | that guest changes their answer to No or Maybe | their headcount is freed and a later Yes becomes possible if space opens |

### US-016: Manually close and reopen RSVPs

**Priority:** medium

> As a organiser, I want to close and reopen RSVPs for my event, so that I control when people can respond.

| ID | Given | When | Then |
|---|---|---|---|
| AC-046 | I own an event with RSVPs open | I close RSVPs | the public page shows 'RSVPs are closed' and no new or updated answers are accepted |
| AC-047 | I own an event I previously closed and its start time has not yet passed | I reopen RSVPs | the RSVP form is available again and answers are accepted |

### US-017: Automatic RSVP closing after start time

**Priority:** medium

> As a organiser, I want RSVPs to close automatically once the event has started, so that no one responds after the event begins without me acting.

| ID | Given | When | Then |
|---|---|---|---|
| AC-048 | an event's start time (in its timezone) has passed | a guest opens the event link | the page shows 'RSVPs are closed' and no answers are accepted |
| AC-049 | an event's start time has passed | a guest tries to submit or update an answer | the submission is refused because RSVPs are closed |

## EPIC-004: Guest List Viewing, Filtering & CSV Export

Organisers see the guest list for their own events: each guest's name, email, response, extra guests and answer time, filterable by response, with a total headcount (Yes plus extra guests). Organisers can export one event's guest list as a CSV file. Guest emails remain private to the organiser and are never shown publicly. No guest-facing consent, export or erasure workflow is provided, and guest data is retained until the organiser deletes the event or their account.

### US-018: View an event's guest list

**Priority:** high

> As a organiser, I want to see who has responded to my event, so that I know who is coming and can plan accordingly.

| ID | Given | When | Then |
|---|---|---|---|
| AC-050 | I own an event with RSVPs | I open its guest list | I see each guest's name, email, response, extra guests and answer time, with a total headcount equal to Yes answers plus their extra guests |
| AC-051 | I am signed in | I attempt to view the guest list of an event I do not own | access is refused |
| AC-052 | I own an event with no RSVPs yet | I open its guest list | I see an empty state and a headcount of zero |

### US-019: Filter the guest list by response

**Priority:** medium

> As a organiser, I want to filter the guest list by Yes, No or Maybe, so that I can focus on a particular group of responders.

| ID | Given | When | Then |
|---|---|---|---|
| AC-053 | I am viewing a guest list with mixed responses | I filter by a response type | only guests with that response are shown |
| AC-054 | I have applied a response filter | I clear the filter | all responders are shown again |

### US-020: Export a guest list as CSV

**Priority:** medium

> As a organiser, I want to download one event's guest list as a CSV file, so that I can use the data in a spreadsheet.

| ID | Given | When | Then |
|---|---|---|---|
| AC-055 | I own an event with RSVPs | I export the guest list | a CSV file downloads containing each guest's name, email, response, extra guests and answer time |
| AC-056 | I own an event with no RSVPs | I export the guest list | a CSV file downloads with the header row and no data rows |

### US-021: Guest emails kept private (assumption)

**Priority:** high

> As a organiser, I want guest emails to be visible only to me, so that guests' contact details are not exposed to the public.

| ID | Given | When | Then |
|---|---|---|---|
| AC-057 | a guest has submitted an RSVP with their email | any guest views the public event page | no guest email, name or headcount is visible there |
| AC-058 | I am the event's owner and signed in | I view the guest list or CSV export | I can see guest emails, and no other organiser can |

### US-022: Guest data retention and no consent/erasure workflow (assumption)

**Priority:** low

> As a organiser, I want guest data to be retained until I delete the event or my account, so that I understand there is no separate guest-facing consent, export or erasure flow in this version.

| ID | Given | When | Then |
|---|---|---|---|
| AC-059 | guests have RSVP'd | I take no action | their name and email are retained and no consent banner, guest data-export or guest erasure workflow is offered, and no specific regional regime (e.g. GDPR) is targeted beyond 'emails visible only to the organiser' |
| AC-060 | I delete an event or my account | the deletion completes | the associated guest RSVP data is removed |
| AC-061 | RSVPs are not verified in this version | anyone with the link submits any name and email | the answer is accepted without an email ownership or confirmation check, consistent with the 'under a minute, no account' goal |

## EPIC-005: Responsive Delivery, Security & Scope Boundaries

The product is a responsive web app usable down to 360px, built with React (TypeScript), FastAPI (Python) and PostgreSQL, with hashed passwords and session-based organiser auth, for a demo-scale deployment with no hard deadline. It is free to use with no payments or tickets, and email sending, multi-organiser teams, recurring events and calendar integrations are out of scope.

### US-023: Responsive web app usable at 360px

**Priority:** high

> As a guest or organiser on a small phone, I want the pages to be usable on a 360px-wide screen, so that I can RSVP or manage events on any device.

| ID | Given | When | Then |
|---|---|---|---|
| AC-062 | I open the public event page or RSVP form on a 360px-wide viewport | the page renders | all content and form controls are readable and usable without horizontal scrolling |
| AC-063 | I open an organiser page on a 360px-wide viewport | the page renders | the layout adapts and remains usable |

### US-024: Secure credentials and sessions

**Priority:** critical

> As a organiser, I want my password stored securely and my session managed safely, so that my account cannot be easily compromised.

| ID | Given | When | Then |
|---|---|---|---|
| AC-064 | I set or change a password | it is stored | it is kept only as a salted hash and never stored or shown in plain text |
| AC-065 | my session has expired or I have signed out or my account has been removed | a request is made with that session | the session is rejected and access to organiser pages is refused |

### US-025: Public event page performance

**Priority:** low

> As a guest, I want the public event page to load quickly, so that I can RSVP without waiting.

| ID | Given | When | Then |
|---|---|---|---|
| AC-066 | the app runs at demo scale with modest traffic | a guest opens a valid public event page | it loads in under 2 seconds under normal demo conditions |

### US-026: Free to use with excluded features (assumption)

**Priority:** low

> As a organiser, I want the product to be free with no billing and no out-of-scope features, so that expectations match the delivered scope.

| ID | Given | When | Then |
|---|---|---|---|
| AC-067 | payments and ticketing are out of scope | I use the product | no billing, payment or ticket feature is presented and the product is free to use |
| AC-068 | email sending, multi-organiser teams, recurring events and calendar integrations are out of scope | I use the product | none of these features is offered, and no invitation, reminder or confirmation email is sent |
<!-- sdlc:auto:end epics -->
