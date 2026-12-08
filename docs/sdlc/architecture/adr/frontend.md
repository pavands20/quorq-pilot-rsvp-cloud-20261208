<!-- sdlc:auto:start adr -->
# ADR-0001: Use React 19 for Frontend

Status: Accepted  
Date: 2026-12-08

## Context and Problem Statement

Which Frontend technology does the project use? Decided in architecture v1.

## Considered Options

- React 19
- Vue
- SvelteKit

## Decision Outcome

Chosen option: React 19, because Approved stack. One component model builds the shared RSVP form, filters and counts once and reuses them across public and organiser screens, with TypeScript catching rule mistakes (extras only for Yes, future-date checks) before a guest hits them.

## Consequences

A SPA needs an explicit responsive pass to stay usable at 360px (NFR-008); handled with a mobile-first layout and no fixed-width tables.
<!-- sdlc:auto:end adr -->