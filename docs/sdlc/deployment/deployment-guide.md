# Deployment Guide

> Maintained by QuorQ AI SDLC. Text between `sdlc:auto` markers is regenerated; anything outside them is yours and is kept.

<!-- sdlc:auto:start how-it-deploys -->
Pushes to `main` run `.github/workflows/deploy.yml`, which builds the API image (if there is a backend) and deploys the SPA to AWS Amplify. Commits touching only `docs/sdlc/**` don't deploy. Deployments can also be started from the platform's Deployment tab.
<!-- sdlc:auto:end how-it-deploys -->

<!-- sdlc:auto:start environments -->
| Name | Service | Runtime | Scaling | Environment |
|---|---|---|---|---|
| Web SPA | S3 + CloudFront static hosting | React 19 static build | CDN-served, no app scaling needed | dev |
| RSVP API | Small container/instance (ECS Fargate or EC2) | FastAPI 0.115 on Python / Uvicorn | Single small task for demo scale | dev |
| Database | Amazon RDS for PostgreSQL | PostgreSQL 16 | Single small managed instance | dev |
<!-- sdlc:auto:end environments -->

<!-- sdlc:auto:start live -->
**Frontend URL:** https://pee717b66c70c.d3j61xaup4zgrx.amplifyapp.com

**Backend URL:** https://44-225-79-146.sslip.io/apps/ee717b66c70c/

**Database:** PostgreSQL · app

**Version:** a1d1c4e84675

**Commit:** `a1d1c4e`

**Finished:** 2026-12-08
<!-- sdlc:auto:end live -->

<!-- sdlc:auto:start topology -->
```mermaid
graph LR
  n_Web_SPA["Web SPA<br/>S3 + CloudFront static hosting"]
  n_RSVP_API["RSVP API<br/>Small container/instance (ECS Fargate or EC2)"]
  n_Database["Database<br/>Amazon RDS for PostgreSQL"]
  n_Web_SPA -->|"HTTPS"| n_RSVP_API
  n_RSVP_API -->|"PostgreSQL/TLS"| n_Database
```
<!-- sdlc:auto:end topology -->
