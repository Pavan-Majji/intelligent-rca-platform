# Architecture

## Big picture

```
 Browser ──HTTP──> frontend (React, nginx or Vite)
                       │  /api/v1/*
                       ▼
                  backend (FastAPI)  ──> SQLite (data/rca.db)
                       │
        ┌──────────────┼───────────────┐
        ▼              ▼               ▼
  faults/ (docker,   telemetry/      runs/R0001/...
   flagd, tc)       (Prometheus,
        │            Jaeger, logs)
        └──────> OpenTelemetry Demo (env/) <──────┘
```

* The demo is the **target system** (black box). We break it on purpose and watch it.
* The backend contains the REST API and the research modules.
* The frontend only calls `/api/v1/*`; it never reads files or the database.

## Backend layers

Dependencies point one way: `api -> services -> repositories -> db`.

| Layer | Knows about | Must not |
|---|---|---|
| `api/v1/*.py` (routers) | HTTP, schemas, service classes | contain business rules or SQL |
| `services/*.py` | repositories, domain errors | know about HTTP or FastAPI |
| `repositories/*.py` | SQLAlchemy | contain business rules |
| `db/` | tables and sessions | import services or API |

**Request flow** (`POST /api/v1/experiments/run`): middleware adds a request id -> router validates the body with `ExperimentCreate` -> `deps.py` builds `ExperimentService` with a session-bound repository -> service checks the target exists, allocates `R000N`, saves -> router returns `ExperimentOut` (HTTP 202). Any `AppError` becomes the standard error JSON.

**Wiring:** `main.create_app()` builds the app; `api/router.py` lists every router; `api/deps.py` creates services per request from `app.state` (database, HTTP client, settings). Tests replace pieces through `create_app(settings)` and `app.state`.

**Sync vs async:** database endpoints are `def` (FastAPI runs them in a thread pool). `GET /health/ready` is `async def` because it makes concurrent network calls.

## Frontend layers

`pages -> hooks -> services/api -> backend`. Components receive data through props and never call `fetch`.

* `features/<name>/pages` compose screens; `features/<name>/hooks` fetch data (`useAsync` + an API module).
* `services/api/ApiClient` handles JSON, timeouts, cancellation and turns every failure into an `ApiError` with the backend's error `code`.
* Theme (light, dark, system) and backend health are shared through two providers in `App.jsx`.

## Adding a feature (example: "incidents")

1. Backend: `schemas/ranking.py` -> `repositories/ranking_repository.py` -> `services/ranking_service.py` -> `api/v1/incidents.py` -> one line in `api/router.py` -> tests.
2. Frontend: `services/api/incidentsApi.js` -> `features/incidents/{hooks,components,pages}` -> entry in `config/routes.js` -> `<Route>` in `app/AppRoutes.jsx`.

## Decisions and limits

* SQLite for development; switch with `RCA_DATABASE_URL`. Tables are created at start-up; adopt Alembic migrations when the schema stabilises.
* No authentication: this is a local research tool. Do not expose it on a public network.
* `POST /experiments/run` only **queues** an experiment. The runner that executes it is the next piece of work (Pavan, Weeks 3-4).
