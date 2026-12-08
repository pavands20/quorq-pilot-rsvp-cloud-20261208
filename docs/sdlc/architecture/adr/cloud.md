<!-- sdlc:auto:start adr -->
# ADR-0004: Use AWS for Cloud

Status: Accepted  
Date: 2026-12-08

## Context and Problem Statement

Which Cloud technology does the project use? Decided in architecture v1.

## Considered Options

- AWS
- Render
- Fly.io

## Decision Outcome

Chosen option: AWS, because Approved stack. A small container/instance for FastAPI, S3/CloudFront for the React build and RDS PostgreSQL meet the under-2-second public-page goal at demo scale with a standard small setup.

## Consequences

Multiple AWS services to wire up for a small app, but each is minimally sized and needs no autoscaling for modest traffic.
<!-- sdlc:auto:end adr -->