# Planning

> Maintained by QuorQ AI SDLC. Text between `sdlc:auto` markers is regenerated; anything outside them is yours and is kept.

<!-- sdlc:auto:start narrative -->
### EPIC-001 · approved · source: planning:EPIC-001

Organisers can create an account, sign in, sign out, and reach management pages only while signed in; passwords are stored hashed.

Goal: deliver organiser account creation, sign-in/out, and session-protected access to organiser pages, with passwords stored only in hashed form. Password reset/recovery is explicitly out of scope because email sending is out of scope, so a forgotten password cannot be recovered. Stories: US-001 sign-up, US-002 sign-in, US-003 sign-out/session end, US-004 protected organiser-page access, US-005 no-password-recovery assumption.

**Related:** US-001, US-002, US-003, US-004, US-005

### EPIC-002 · approved · source: planning:EPIC-002

Organisers create, edit, delete and list their own events, each with a timezone, a unique hard-to-guess public link, and Yes/No/Maybe counts.

Goal: full event lifecycle management (create/edit/delete/list) restricted to the owning organiser. Events carry title, optional description, required future date/start time, required location, optional capacity, and an organiser-chosen timezone used for display and validation. Each event gets a unique, hard-to-guess public link. Stories: US-006 create event, US-007 per-event timezone, US-008 unique public link, US-009 edit own event, US-010 delete own event with confirmation, US-011 my events list (upcoming first, then past, with Yes/No/Maybe counts).

**Related:** US-006, US-007, US-008, US-009, US-010, US-011

### EPIC-003 · approved · source: planning:EPIC-003

Guests view the public event page and submit an RSVP without an account; capacity and closing rules govern when Yes answers are accepted.

Goal: public event viewing and RSVP capture (name, valid email, Yes/No/Maybe, extra guests 0-5 for Yes only), with re-answering by the same email updating the prior answer. Capacity enforcement refuses further Yes answers with 'This event is full' once Yes-plus-extra-guests reaches capacity, while No/Maybe remain accepted. Organisers can manually close/reopen RSVPs, and RSVPs auto-close once the event's start time passes (evaluated in the event's own timezone), showing 'RSVPs are closed'. The public page never shows attendee names, headcount or guest emails, and RSVPs are not verified. Stories: US-012 view public page, US-013 submit RSVP, US-014 update answer via same email, US-015 capacity enforcement, US-016 manual close/reopen, US-017 automatic closing after start time.

**Related:** US-012, US-013, US-014, US-015, US-016, US-017

### EPIC-004 · approved · source: planning:EPIC-004

Organisers view, filter and export their event's guest list; guest emails stay private to the owning organiser and are retained until deletion.

Goal: guest-list visibility (name, email, response, extra guests, answer time, total headcount) restricted to the owning organiser, with filtering by response and CSV export. Guest emails are never shown on the public page. No guest-facing consent, export or erasure workflow is provided; guest data is retained until the organiser deletes the event or account. RSVPs are not verified (no email-ownership check), consistent with the no-account, under-a-minute goal. No specific regional privacy regime (e.g. GDPR) is targeted. Stories: US-018 view guest list, US-019 filter by response, US-020 CSV export, US-021 guest emails kept private (assumption), US-022 guest data retention / no consent-erasure workflow (assumption).

**Related:** US-018, US-019, US-020, US-021, US-022

### EPIC-005 · approved · source: planning:EPIC-005

The product is a responsive web app (React/TypeScript, FastAPI/Python, PostgreSQL) usable down to 360px, with secure credential/session handling, demo-scale performance, and a defined set of excluded features.

Goal: non-functional and scope-boundary delivery -- responsive layout usable without horizontal scrolling at 360px width; passwords stored as salted hashes and sessions rejected once expired, signed out, or after account removal; public event page loads in under 2 seconds under normal demo conditions; free to use with no payments/ticketing, and no email sending, multi-organiser teams, recurring events or calendar integrations. Demo-scale deployment with no hard deadline. Stories: US-023 responsive at 360px, US-024 secure credentials/sessions, US-025 public page performance, US-026 free-to-use/excluded-features assumption.

**Related:** US-023, US-024, US-025, US-026

### SPRINT-1 · approved · source: planning:SPRINT-1

Sprint 1 stands up organiser authentication end to end -- sign-up, sign-in, sign-out, protected organiser pages -- plus credential/session security hardening.

Capacity: 20 points. Goal (verbatim): 'Stand up organiser authentication: sign-up, sign-in, sign-out, protected organiser pages, and credential/session security hardening.' Story-to-sprint assignment is inferred from this goal text since the plan's item list gives points/role per story but no explicit sprint field: EPIC-001 stories US-001 through US-005 map directly; US-024 (Secure credentials and sessions, from EPIC-005) is inferred here from the 'credential/session security hardening' phrase.

**Related:** EPIC-001, US-001, US-002, US-003, US-004, US-005, US-024

### SPRINT-2 · approved · source: planning:SPRINT-2

Sprint 2 delivers core event management: timezone-aware event creation and validation, unique public links, editing and deletion.

Capacity: 20 points. Goal (verbatim): 'Deliver core event management: create events with timezone-aware validation, unique public links, edit and delete.' Story-to-sprint assignment inferred from goal wording (no explicit sprint field in the plan item list): US-006 create event, US-007 timezone, US-008 unique public link, US-009 edit, US-010 delete. US-011 (my events list) is not mentioned in this goal and is instead inferred under Sprint 3.

**Related:** EPIC-002, US-006, US-007, US-008, US-009, US-010

### SPRINT-3 · approved · source: planning:SPRINT-3

Sprint 3 launches the organiser events list and the guest-facing experience: public event page, RSVP submission and updates, and manual RSVP close.

Capacity: 20 points. Goal (verbatim): 'Launch the organiser events list and the guest-facing experience: public event page, RSVP submission and updates, manual close.' Story-to-sprint assignment inferred from goal wording: US-011 my events list, US-012 public event page, US-013 submit RSVP, US-014 update answer via same email, US-016 manual close/reopen. Automatic closing (US-017) and capacity enforcement (US-015) are not mentioned here and are inferred under Sprint 4 instead.

**Related:** EPIC-002, EPIC-003, US-011, US-012, US-013, US-014, US-016

### SPRINT-4 · approved · source: planning:SPRINT-4

Sprint 4 enforces RSVP capacity and automatic closing, and delivers the guest list with filtering and CSV export.

Capacity: 20 points. Goal (verbatim): 'Enforce RSVP capacity and automatic closing, and deliver the guest list with filtering and CSV export.' Story-to-sprint assignment inferred from goal wording: US-015 capacity enforcement, US-017 automatic closing, US-018 view guest list, US-019 filter by response, US-020 CSV export. US-021 (guest emails private) and US-022 (retention/no-erasure) are also inferred here as part of delivering the guest list, though US-021 is also referenced under Sprint 5's privacy-verification goal -- the plan does not disambiguate which sprint owns it, so both are noted.

**Related:** EPIC-003, EPIC-004, US-015, US-017, US-018, US-019, US-020, US-021, US-022

### SPRINT-5 · approved · source: planning:SPRINT-5

Sprint 5 verifies guest-data privacy, polishes 360px responsiveness and page performance, and confirms the product's out-of-scope boundaries.

Capacity: 20 points. Goal (verbatim): 'Verify guest-data privacy, polish 360px responsiveness and page performance, and confirm out-of-scope boundaries.' Story-to-sprint assignment inferred from goal wording: US-023 responsive at 360px, US-025 page performance, US-026 free-to-use/excluded-features. 'Verify guest-data privacy' is inferred to reference US-021 (guest emails kept private) as a verification pass -- note this may overlap with US-021's build work inferred under Sprint 4, since the plan's item list does not state an explicit sprint field per story.

**Related:** EPIC-004, EPIC-005, US-021, US-023, US-025, US-026
<!-- sdlc:auto:end narrative -->
