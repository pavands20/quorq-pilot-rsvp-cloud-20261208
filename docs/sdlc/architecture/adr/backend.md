<!-- sdlc:auto:start adr -->
# ADR-0002: Use FastAPI 0.115 for Backend

Status: Accepted  
Date: 2026-12-08

## Context and Problem Statement

Which Backend technology does the project use? Decided in architecture v1.

## Considered Options

- FastAPI 0.115
- Django REST Framework
- Flask

## Decision Outcome

Chosen option: FastAPI 0.115, because Approved stack. Pydantic validation expresses the field limits (title 120, description 2000, capacity 1-1000, extras 0-5) at the edge with clear messages, and the app's capacity math, timezone future-date checks and CSV export need no extra machinery.

## Consequences

Session handling and ownership checks are written explicitly rather than inherited from a batteries-included framework, which is a small, well-scoped amount of code here.
<!-- sdlc:auto:end adr -->