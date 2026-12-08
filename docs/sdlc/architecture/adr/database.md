<!-- sdlc:auto:start adr -->
# ADR-0003: Use PostgreSQL 16 for Database

Status: Accepted  
Date: 2026-12-08

## Context and Problem Statement

Which Database technology does the project use? Decided in architecture v1.

## Considered Options

- PostgreSQL 16
- MySQL
- SQLite

## Decision Outcome

Chosen option: PostgreSQL 16, because Approved stack. Relational constraints enforce one answer per email per event (case-insensitive) and cascade deletion of RSVPs with their event, keeping capacity and no-duplicate behaviour correct under concurrent RSVPs.

## Consequences

A managed relational DB is more than tens of organisers strictly need, but RDS removes patching and gives encryption at rest for guest email for free.
<!-- sdlc:auto:end adr -->