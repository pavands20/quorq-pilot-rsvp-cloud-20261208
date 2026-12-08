# Developer Guide

> Maintained by QuorQ AI SDLC. Text between `sdlc:auto` markers is regenerated; anything outside them is yours and is kept.

<!-- sdlc:auto:start status -->
_Up to date._
<!-- sdlc:auto:end status -->

<!-- sdlc:auto:start source -->
Generated from commit `8eab64a` · model `claude-sonnet-5`
<!-- sdlc:auto:end source -->

<!-- sdlc:auto:start overview -->
Event RSVP Cloud is a generated monorepo with two independent applications: a React 19 single-page frontend (Vite-built) implementing the approved event/RSVP screens against seeded sample data, and a FastAPI 0.115 backend that currently only exposes a health check and a minimal auth scaffold (login/me) backed by SQLAlchemy models and Alembic migrations, defaulting to SQLite locally and PostgreSQL in deployment/tests. The two are not yet wired together: the frontend's generated OpenAPI client exists but the backend has no feature endpoints beyond auth and health.
<!-- sdlc:auto:end overview -->

<!-- sdlc:auto:start prerequisites -->
- Node.js with npm (frontend: React 19 / Vite 6 toolchain)
- Python 3.12 (backend base image per backend/Dockerfile)
- pip
- Docker and Docker Compose (optional, to run the PostgreSQL 16 service in docker-compose.yml)
<!-- sdlc:auto:end prerequisites -->

<!-- sdlc:auto:start setup -->
1. Clone the repository.
2. Copy the root .env.example to .env and fill in values before running either app.
3. cd frontend && npm install
4. cd backend && pip install -r requirements.txt
5. (Optional) Start a PostgreSQL database with: docker compose up -d db  (run from the repo root; the backend defaults to a local SQLite file at backend/app.db if DATABASE_URL is not set)
6. Start the backend: cd backend && uvicorn app.main:app --reload (it runs Alembic migrations and seeding on startup via the app lifespan)
7. Start the frontend: cd frontend && npm run dev
<!-- sdlc:auto:end setup -->

<!-- sdlc:auto:start run -->
| Name | Command | Description |
|---|---|---|
| frontend dev | `npm run dev` | Runs the Vite dev server for the React SPA (frontend/) |
| frontend build | `npm run build` | Bundles the frontend with Vite (does not typecheck) |
| frontend preview | `npm run preview` | Serves the production build locally |
| backend dev | `uvicorn app.main:app --reload` | Runs the FastAPI backend (run from backend/) with auto-reload |
| db (compose) | `docker compose up -d db` | Starts the PostgreSQL 16 service defined in docker-compose.yml |
| gen:api | `npm run gen:api` | Regenerates frontend/src/api/schema.ts from the backend's exported OpenAPI document |
<!-- sdlc:auto:end run -->

<!-- sdlc:auto:start structure -->
| Path | Purpose |
|---|---|
| `.devcontainer` | Dev container configuration for a consistent local environment |
| `.quorq` | Quorq platform metadata (handoff.json) used by the AI SDLC platform, not application code |
| `backend` | FastAPI service: app code, Alembic migrations, scripts, and tests |
| `backend/app` | Application package: main.py entrypoint, models.py, schemas.py, auth.py, database.py, routers/ |
| `backend/alembic` | Alembic migration environment and versioned migration scripts |
| `backend/scripts` | Utility scripts: export_openapi.py (exports the OpenAPI doc) and smoke.py |
| `backend/tests` | Pytest suite split into unit/ and integration/ test packages |
| `frontend` | React 19 + Vite single-page application |
| `frontend/src` | Application source: blocks/ (UI building blocks), api/ (generated OpenAPI client and schema), lib/ (api/session, navigation, ui/icon helpers) |
| `frontend/e2e` | Playwright end-to-end specs and support helpers |
<!-- sdlc:auto:end structure -->

<!-- sdlc:auto:start conventions -->
- Backend Pydantic models all extend a shared ApiModel base (app/api_model.py) so JSON keys are camelCase while Python code stays snake_case
- One SQLAlchemy model class per entity in models.py; one Pydantic Create/Read schema pair per entity in schemas.py
- Routers are organized one per architecture component under app/routers/, included into the FastAPI app in main.py
- Unimplemented routes return a typed StubResponse (status not_implemented) rather than failing, so the API and its OpenAPI doc stay complete during generation
- Backend tests are split into tests/unit and tests/integration, and both frontend and backend test runs emit JUnit XML into a fixed reports/junit/ directory for the platform's test dashboard
- Frontend component tests live beside the component they cover and are matched by Vitest's src/**/*.{test,spec}.{ts,tsx} pattern; Playwright specs live under e2e/
- Frontend never calls fetch directly; all API calls go through the generated client in src/api/client.ts, kept in sync with the backend via npm run gen:api
- Session auth token is returned in the /auth/login response body (not a cookie, since frontend and API are on different origins) and is stored via localStorage helpers in src/lib/api.ts, sent as a bearer token on later calls
<!-- sdlc:auto:end conventions -->

<!-- sdlc:auto:start testing -->
| Name | Command | Description |
|---|---|---|
| frontend unit | `npm test` | Runs Vitest component tests (vitest run --passWithNoTests) |
| frontend lint | `npm run lint` | Runs ESLint over the frontend; this is the gate the platform runs during development |
| frontend e2e | `npm run test:e2e` | Runs Playwright acceptance tests from e2e/; boots backend and frontend locally unless E2E_BASE_URL is set |
| frontend typecheck | `npm run typecheck` | Runs tsc --noEmit (not run by npm run build) |
| backend tests | `pytest` | Runs the backend pytest suite (tests/unit, tests/integration); requires PostgreSQL per TESTING.md |
| backend lint | `ruff check .` | Lints the backend Python code |
<!-- sdlc:auto:end testing -->

<!-- sdlc:auto:start troubleshooting -->
| Problem | Solution |
|---|---|
| Frontend cannot reach the backend / browser blocks the request (CORS) | Set ALLOWED_ORIGINS (comma-separated) to the frontend's origin when deploying; locally the backend already allows http://localhost:5173 and http://127.0.0.1:5173 by default |
| Backend fails to start with an error about alembic.ini being missing | Ensure alembic.ini and the alembic/ directory sit alongside app/ (the Dockerfile copies both); the app runs migrations on startup and cannot prepare the database without them |
| pytest fails or behaves unexpectedly against the default SQLite database | Point DATABASE_URL at a PostgreSQL instance (e.g. via docker compose up -d db) as described in TESTING.md; the test suite targets PostgreSQL |
| npm run build succeeds but the app fails in deployment | Run npm run typecheck (tsc --noEmit) separately, since npm run build does not typecheck and generated screens can still fail strict TypeScript checks |
| Frontend screens show only seeded/sample data | This is expected: the frontend has not yet been wired to the backend's real endpoints beyond auth and health, per README.md |
<!-- sdlc:auto:end troubleshooting -->
