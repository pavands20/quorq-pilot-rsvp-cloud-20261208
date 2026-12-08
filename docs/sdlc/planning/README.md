# Planning

> Maintained by QuorQ AI SDLC. Text between `sdlc:auto` markers is regenerated; anything outside them is yours and is kept.

<!-- sdlc:auto:start narrative -->
### EPIC-001 · approved · source: planning:EPIC-001

Organiser account creation, sign-in/out, and session-protected access to organiser pages.

Organisers create an account with email and password, sign in and out, and reach their management pages only when signed in. Passwords are stored hashed and sessions can be ended by signing out. Because sending email is out of scope, there is no password reset or recovery: a forgotten password cannot be recovered.

**Related:** US-001, US-002, US-003, US-004, US-005

### EPIC-002 · approved · source: planning:EPIC-002

Event creation, editing, deletion and listing, each event carrying a timezone and a unique public link, scoped to the owning organiser.

Organisers create events with title, optional description, a required future date/start time, a required location and optional capacity, each with an organiser-chosen timezone used for display and validation. Each event receives a unique, hard-to-guess public link. Organisers can edit any field of their own events, delete them with confirmation (which also removes their RSVPs), and view a list of their own events ordered upcoming first then past with Yes/No/Maybe counts. Organisers can only see and manage their own events.

**Related:** US-006, US-007, US-008, US-009, US-010, US-011

### EPIC-003 · approved · source: planning:EPIC-003

The public event page and RSVP capture flow, including email-based answer updates, capacity enforcement, and manual/automatic closing.

Anyone with an event's link sees the event details and an RSVP form taking name, valid email, response (Yes/No/Maybe) and extra guests (0-5, Yes only). Re-answering with the same email updates that email's prior answer. When Yes answers plus extra guests reach capacity, further Yes answers are refused with 'This event is full' while No/Maybe are still accepted. Organisers can manually close/reopen RSVPs and RSVPs auto-close once the start time passes; a closed event shows 'RSVPs are closed'. The public page never shows attendee names, headcount or guest emails. RSVPs are not verified.

**Related:** US-012, US-013, US-014, US-015, US-016, US-017

### EPIC-004 · approved · source: planning:EPIC-004

Guest list viewing, filtering and CSV export for an organiser's own events, with guest emails kept private.

Organisers see the guest list for their own events: each guest's name, email, response, extra guests and answer time, filterable by response, with a total headcount (Yes plus extra guests). Organisers can export one event's guest list as a CSV file. Guest emails remain private to the organiser and are never shown publicly. No guest-facing consent, export or erasure workflow is provided, and guest data is retained until the organiser deletes the event or their account.

**Related:** US-018, US-019, US-020, US-021, US-022

### EPIC-005 · approved · source: planning:EPIC-005

Cross-cutting delivery qualities: responsive design down to 360px, secure credentials/sessions, page-load performance, and explicit out-of-scope boundaries.

The product is a responsive web app usable down to 360px, built with React (TypeScript), FastAPI (Python) and PostgreSQL, with hashed passwords and session-based organiser auth, for a demo-scale deployment with no hard deadline. It is free to use with no payments or tickets, and email sending, multi-organiser teams, recurring events and calendar integrations are out of scope.

**Related:** US-023, US-024, US-025, US-026
<!-- sdlc:auto:end narrative -->
