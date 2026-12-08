# Architecture

> Maintained by QuorQ AI SDLC. Text between `sdlc:auto` markers is regenerated; anything outside them is yours and is kept.

<!-- sdlc:auto:start narrative -->
## Overview

### ARCH-SUMMARY · approved · source: architecture:summary

Event RSVP Cloud is a demo-scale, responsive web app letting small organisers publish events and collect account-free guest RSVPs via a hard-to-guess public link. The approved architecture pairs a React 19 SPA with a FastAPI backend and a PostgreSQL database, deployed across three AWS services.

Approved architecture, version 1. Organiser screens and the public event page are a single React 19 SPA served from S3/CloudFront; a FastAPI 0.115 backend enforces all field, capacity, timezone and closing rules and issues opaque session tokens; PostgreSQL 16 constraints guarantee one-answer-per-email-per-event and cascade deletion of RSVPs with their event. SPA and API are served from two separate AWS origins; organiser auth uses server-side sessions with a bearer token the frontend stores and sends on every call.

**Related:** ARCH-COMP-FRONTEND, ARCH-COMP-BACKEND, ARCH-COMP-DATABASE

### ARCH-COMP-FRONTEND · approved · source: architecture:component:frontend

Web SPA built in React 19 providing all organiser screens and the public event/RSVP page, responsive down to 360px.

Covers sign-up/in/out, events list, create/edit, guest list, filter, CSV download trigger, plus the public event page and RSVP form. Stores the session token issued at sign-in and sends it as Authorization: Bearer on every organiser API call.

**Related:** ARCH-PATH-AUTH, ARCH-DEPLOY-SPA, ARCH-TECH-FRONTEND

### ARCH-COMP-BACKEND · approved · source: architecture:component:backend

RSVP API built in FastAPI 0.115 that owns all business-rule enforcement: validation, auth, ownership, capacity, closing and exports.

Validates title/location/description lengths, future-date in event timezone, capacity 1-1000 and extras 0-5; hashes passwords; issues and revokes opaque session tokens; enforces that an organiser can only act on their own events; computes capacity math; auto-closes RSVPs after start time; generates public link tokens; produces CSV exports.

**Related:** ARCH-PATH-RSVP, ARCH-PATH-AUTH, ARCH-DEPLOY-API, ARCH-TECH-BACKEND

### ARCH-COMP-DATABASE · approved · source: architecture:component:database

PostgreSQL 16 database storing organisers, events, RSVPs and sessions.

Enforces unique email-per-event, cascade delete of RSVPs with their event, and relational counts used for capacity math and Yes/No/Maybe tallies.

**Related:** ARCH-ENTITY-ORGANISERS, ARCH-ENTITY-EVENTS, ARCH-ENTITY-RSVPS, ARCH-ENTITY-SESSIONS, ARCH-DEPLOY-DB, ARCH-TECH-DATABASE

### ARCH-PATH-RSVP · approved · source: architecture:critical_path:rsvp_submit

End-to-end flow for a guest submitting or updating an RSVP, with capacity and closing enforcement.

Guest opens a public link and posts an RSVP. The API verifies the event exists and is open (not manually closed and start time not passed, in the event's own timezone), upserts the answer by (event, email), and for a Yes response enforces capacity = sum of Yes answers plus their extras. A guest moving their answer off Yes frees up headcount for others.

**Related:** ARCH-EP-PUBLIC-EVENT, ARCH-EP-PUBLIC-RSVP, ARCH-ENTITY-RSVPS, ARCH-ENTITY-EVENTS, ARCH-COMP-BACKEND

### ARCH-PATH-AUTH · approved · source: architecture:critical_path:organiser_signin

End-to-end flow for organiser sign-in using opaque, server-side session tokens.

Organiser posts email and password. The API verifies the salted password hash, creates a server-side session row with a random opaque token and expiry, and returns the token in the response body. The SPA stores the token and sends it as a bearer token on subsequent calls; sign-out deletes the session row on the server.

**Related:** ARCH-EP-SIGNIN, ARCH-EP-SIGNOUT, ARCH-ENTITY-SESSIONS, ARCH-ENTITY-ORGANISERS, ARCH-COMP-FRONTEND, ARCH-COMP-BACKEND

### ARCH-ENTITY-ORGANISERS · approved · source: architecture:entity:organisers

Data model for organiser accounts.

Columns: id, email, password_hash, created_at.

**Related:** ARCH-PATH-AUTH, ARCH-COMP-DATABASE

### ARCH-ENTITY-EVENTS · approved · source: architecture:entity:events

Data model for events created by organisers, including the public link token and closing state.

Columns: id, organiser_id, link_token, title, description, location, start_at, timezone, capacity, rsvps_closed, created_at.

**Related:** ARCH-PATH-RSVP, ARCH-COMP-DATABASE

### ARCH-ENTITY-RSVPS · approved · source: architecture:entity:rsvps

Data model for guest RSVP answers tied to a single event.

Columns: id, event_id, name, email, response, extra_guests, answered_at. Cascade-deleted when the parent event is deleted; unique per (event, email) to support upsert-by-email behavior.

**Related:** ARCH-PATH-RSVP, ARCH-ENTITY-EVENTS, ARCH-COMP-DATABASE

### ARCH-ENTITY-SESSIONS · approved · source: architecture:entity:sessions

Data model for server-side organiser sessions backing opaque bearer tokens.

Columns: token, organiser_id, created_at, expires_at.

**Related:** ARCH-PATH-AUTH, ARCH-ENTITY-ORGANISERS, ARCH-COMP-DATABASE

### ARCH-EP-SIGNUP · approved · source: architecture:endpoint:POST /auth/sign-up

Endpoint to create an organiser account.

POST /auth/sign-up takes email and password (min 8 characters). Refuses a duplicate email and invalid format with clear messages, then signs the organiser in.

**Related:** ARCH-ENTITY-ORGANISERS, ARCH-COMP-BACKEND

### ARCH-EP-SIGNIN · approved · source: architecture:endpoint:POST /auth/sign-in

Endpoint to authenticate an organiser and start a session.

POST /auth/sign-in verifies credentials against the salted hash and starts a server-side session; returns a generic error on mismatch without revealing whether the email exists.

**Related:** ARCH-PATH-AUTH, ARCH-ENTITY-SESSIONS

### ARCH-EP-SIGNOUT · approved · source: architecture:endpoint:POST /auth/sign-out

Endpoint to end the current organiser session.

POST /auth/sign-out revokes the current session token on the server.

**Related:** ARCH-PATH-AUTH, ARCH-ENTITY-SESSIONS

### ARCH-EP-EVENTS-LIST · approved · source: architecture:endpoint:GET /events

Endpoint listing the signed-in organiser's own events.

GET /events returns the organiser's own events, upcoming first then past, each with Yes/No/Maybe counts.

**Related:** ARCH-ENTITY-EVENTS

### ARCH-EP-EVENTS-CREATE · approved · source: architecture:endpoint:POST /events

Endpoint to create a new event.

POST /events validates field lengths, a future start time in the chosen timezone, and capacity 1-1000, then assigns a hard-to-guess link_token.

**Related:** ARCH-ENTITY-EVENTS

### ARCH-EP-EVENTS-GET · approved · source: architecture:endpoint:GET /events/{id}

Endpoint to fetch one of the organiser's own events for editing.

GET /events/{id} returns the event if owned by the signed-in organiser; refused otherwise.

**Related:** ARCH-ENTITY-EVENTS

### ARCH-EP-EVENTS-EDIT · approved · source: architecture:endpoint:PUT /events/{id}

Endpoint to edit an owned event.

PUT /events/{id} allows editing any field of an owned event under the same validation rules used at creation; invalid changes are rejected and the prior value is kept.

**Related:** ARCH-ENTITY-EVENTS

### ARCH-EP-EVENTS-CLOSE · approved · source: architecture:endpoint:POST /events/{id}/close

Endpoint to close or reopen RSVP collection for an event.

POST /events/{id}/close closes or reopens RSVPs; reopening is only allowed while the event's start time has not yet passed.

**Related:** ARCH-ENTITY-EVENTS, ARCH-PATH-RSVP

### ARCH-EP-EVENTS-DELETE · approved · source: architecture:endpoint:DELETE /events/{id}

Endpoint to delete an owned event and its RSVPs.

DELETE /events/{id} deletes an owned event and cascade-removes its RSVPs; the event's public link no longer resolves afterward.

**Related:** ARCH-ENTITY-EVENTS, ARCH-ENTITY-RSVPS

### ARCH-EP-RSVPS-LIST · approved · source: architecture:endpoint:GET /events/{id}/rsvps

Endpoint returning the guest list for an owned event.

GET /events/{id}/rsvps returns name, email, response, extra_guests and answered_at for each RSVP on an owned event, with headcount, and supports an optional response filter.

**Related:** ARCH-ENTITY-RSVPS

### ARCH-EP-RSVPS-CSV · approved · source: architecture:endpoint:GET /events/{id}/rsvps.csv

Endpoint to download an owned event's guest list as CSV.

GET /events/{id}/rsvps.csv exports the owned event's guest list as CSV; when there are no RSVPs it returns a header row only.

**Related:** ARCH-ENTITY-RSVPS

### ARCH-EP-PUBLIC-EVENT · approved · source: architecture:endpoint:GET /public/events/{link_token}

Public endpoint returning event details for the shared link, without any guest data.

GET /public/events/{link_token} returns title, date, start time in the event's own timezone, location, description, and RSVP open/closed status. Never returns names, emails or headcount. Returns 404 'event not found' for unknown or deleted links.

**Related:** ARCH-PATH-RSVP, ARCH-ENTITY-EVENTS

### ARCH-EP-PUBLIC-RSVP · approved · source: architecture:endpoint:POST /public/events/{link_token}/rsvp

Public endpoint for a guest to submit or update their RSVP.

POST /public/events/{link_token}/rsvp submits or updates an RSVP keyed by email; enforces valid email format, extras 0-5 for a Yes response (zeroed for No/Maybe), the capacity rule with message 'This event is full', and refusal once RSVPs are closed or the start time has passed.

**Related:** ARCH-PATH-RSVP, ARCH-ENTITY-RSVPS

### ARCH-EP-ME · approved · source: architecture:endpoint:GET /me

Endpoint the SPA uses on load to resolve the current session.

GET /me resolves the current session for the SPA on load; returns 401 if the session has expired, the organiser signed out, or the account was removed.

**Related:** ARCH-PATH-AUTH, ARCH-ENTITY-SESSIONS

### ARCH-DEPLOY-SPA · approved · source: architecture:deployment_node:Web SPA

Static hosting node for the React SPA build.

Web SPA deployed as a static React 19 build on S3 + CloudFront.

**Related:** ARCH-COMP-FRONTEND, ARCH-TECH-CLOUD

### ARCH-DEPLOY-API · approved · source: architecture:deployment_node:RSVP API

Compute node running the FastAPI backend.

RSVP API deployed on a small container or instance (ECS Fargate or EC2), running FastAPI 0.115 on Python / Uvicorn.

**Related:** ARCH-COMP-BACKEND, ARCH-TECH-CLOUD

### ARCH-DEPLOY-DB · approved · source: architecture:deployment_node:Database

Managed database node for PostgreSQL.

Database deployed as Amazon RDS for PostgreSQL, running PostgreSQL 16.

**Related:** ARCH-COMP-DATABASE, ARCH-TECH-CLOUD

### ARCH-TECH-FRONTEND · approved · source: architecture:technology_decision:Frontend

Approved frontend technology: React 19, over Vue and SvelteKit.

Rationale: one component model builds the shared RSVP form, filters and counts once and reuses them across public and organiser screens; TypeScript catches rule mistakes (extras only for Yes, future-date checks) before a guest hits them.

**Related:** ARCH-COMP-FRONTEND

### ARCH-TECH-BACKEND · approved · source: architecture:technology_decision:Backend

Approved backend technology: FastAPI 0.115, over Django REST Framework and Flask.

Rationale: Pydantic validation expresses the field limits (title 120, description 2000, capacity 1-1000, extras 0-5) at the edge with clear messages; the app's capacity math, timezone future-date checks and CSV export need no extra machinery.

**Related:** ARCH-COMP-BACKEND

### ARCH-TECH-DATABASE · approved · source: architecture:technology_decision:Database

Approved database technology: PostgreSQL 16, over MySQL and SQLite.

Rationale: relational constraints enforce one answer per email per event (case-insensitive) and cascade deletion of RSVPs with their event, keeping capacity and no-duplicate behaviour correct under concurrent RSVPs.

**Related:** ARCH-COMP-DATABASE

### ARCH-TECH-CLOUD · approved · source: architecture:technology_decision:Cloud

Approved cloud platform: AWS, over Render and Fly.io.

Rationale: a small container/instance for FastAPI, S3/CloudFront for the React build, and RDS PostgreSQL meet the under-2-second public-page goal at demo scale with a standard small setup.

**Related:** ARCH-DEPLOY-SPA, ARCH-DEPLOY-API, ARCH-DEPLOY-DB
<!-- sdlc:auto:end narrative -->

<!-- sdlc:auto:start building-blocks -->
## Building Block View

| ID | Name | Technology | Responsibility | Depends on |
|---|---|---|---|---|
| frontend | Web SPA | React 19 | Organiser screens (sign-up/in/out, events list, create/edit, guest list, filter, CSV download trigger) and public event page + RSVP form, responsive down to 360px. Stores the session token and sends Authorization: Bearer on organiser calls. | backend |
| backend | RSVP API | FastAPI 0.115 | Validates all inputs (title/location/description lengths, future-date in event timezone, capacity 1-1000, extras 0-5), hashes passwords, issues and revokes opaque session tokens, enforces ownership, computes capacity math, auto-closes after start time, generates public link tokens, and produces CSV exports. | database |
| database | PostgreSQL Database | PostgreSQL 16 | Stores organisers, events, RSVPs and sessions. Enforces unique email-per-event, cascade delete of RSVPs with their event, and relational counts for capacity and Yes/No/Maybe tallies. | — |

```mermaid
graph TD
  c_frontend["Web SPA"]
  c_backend["RSVP API"]
  c_database["PostgreSQL Database"]
  c_frontend --> c_backend
  c_backend --> c_database
```
<!-- sdlc:auto:end building-blocks -->

<!-- sdlc:auto:start runtime -->
## Runtime View

### Submit or update an RSVP with capacity and closing checks

Guest opens a public link, posts an RSVP. The API verifies the event exists and is open (not manually closed and start time not passed in the event's timezone), upserts by (event, email), and for Yes enforces capacity = sum(Yes answers + extras). A guest moving off Yes frees headcount.

- **Components:** frontend, backend, database
- **Modules:** rsvp_router, event_service, capacity_service, timezone_util
- **Key functions:** get_public_event(link_token), is_rsvp_open(event, now_utc), upsert_rsvp(event_id, email, name, response, extra_guests), yes_headcount(event_id), assert_capacity(event, incoming_extra_guests, email)

```mermaid
sequenceDiagram
  participant G as Guest SPA
  participant A as RSVP API
  participant D as PostgreSQL
  G->>A: POST /public/events/{link_token}/rsvp
  A->>D: SELECT event by link_token
  D-->>A: event row or none
  A->>A: check not found, closed or past start in event timezone
  A->>D: SELECT sum(yes + extras) for capacity
  D-->>A: current headcount
  A->>A: enforce capacity for Yes - This event is full if exceeded
  A->>D: INSERT or UPDATE rsvp by (event_id, email)
  D-->>A: saved rsvp
  A-->>G: 200 confirmation or 409 full
```

### Organiser sign-in with opaque session token

Organiser posts email and password. The API verifies the salted hash, creates a server-side session row with a random opaque token and expiry, and returns the token in the body. The SPA stores it and sends it as a bearer token; sign-out deletes the session.

- **Components:** frontend, backend, database
- **Modules:** auth_router, password_service, session_service
- **Key functions:** verify_password(plain, hash), create_session(organiser_id), resolve_session(token), revoke_session(token)

```mermaid
sequenceDiagram
  participant O as Organiser SPA
  participant A as RSVP API
  participant D as PostgreSQL
  O->>A: POST /auth/sign-in email and password
  A->>D: SELECT organiser by email
  D-->>A: organiser row or none
  A->>A: verify salted hash - generic error if no match
  A->>D: INSERT session with opaque token and expiry
  D-->>A: session saved
  A-->>O: 200 token in body
  O->>A: GET /events with Authorization Bearer token
  A->>D: SELECT session by token and check expiry
  D-->>A: valid session or expired
  A-->>O: own events or 401
```
<!-- sdlc:auto:end runtime -->

<!-- sdlc:auto:start deployment-view -->
## Deployment View

| Name | Service | Runtime | Scaling | Environment |
|---|---|---|---|---|
| Web SPA | S3 + CloudFront static hosting | React 19 static build | CDN-served, no app scaling needed | dev |
| RSVP API | Small container/instance (ECS Fargate or EC2) | FastAPI 0.115 on Python / Uvicorn | Single small task for demo scale | dev |
| Database | Amazon RDS for PostgreSQL | PostgreSQL 16 | Single small managed instance | dev |

| Source | Target | Protocol |
|---|---|---|
| Web SPA | RSVP API | HTTPS |
| RSVP API | Database | PostgreSQL/TLS |

```mermaid
graph LR
  n_Web_SPA["Web SPA<br/>S3 + CloudFront static hosting"]
  n_RSVP_API["RSVP API<br/>Small container/instance (ECS Fargate or EC2)"]
  n_Database["Database<br/>Amazon RDS for PostgreSQL"]
  n_Web_SPA -->|"HTTPS"| n_RSVP_API
  n_RSVP_API -->|"PostgreSQL/TLS"| n_Database
```
<!-- sdlc:auto:end deployment-view -->

<!-- sdlc:auto:start decisions -->
## Architecture Decisions

| Layer | Choice | ADR |
|---|---|---|
| Frontend | React 19 | [ADR-0001](adr/frontend.md) |
| Backend | FastAPI 0.115 | [ADR-0002](adr/backend.md) |
| Database | PostgreSQL 16 | [ADR-0003](adr/database.md) |
| Cloud | AWS | [ADR-0004](adr/cloud.md) |
<!-- sdlc:auto:end decisions -->

<!-- sdlc:auto:start links -->
## Related Documents

- [Data Model](data-model.md)
- [API Specification](api/openapi.yaml)
- [Architecture Decision Records](adr/README.md)
<!-- sdlc:auto:end links -->
