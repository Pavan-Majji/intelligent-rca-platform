# backend

FastAPI application of the Intelligent RCA Platform. Python 3.11+.

```bash
python -m venv .venv && source .venv/bin/activate     # Windows: .venv\Scripts\activate
pip install -r requirements-dev.txt
uvicorn app.main:app --reload --port 8000             # http://127.0.0.1:8000/docs
pytest                                                # tests use an in-memory database
ruff check . && ruff format .
```

## Layers (read top to bottom)

| Folder | Responsibility |
|---|---|
| `app/main.py` | `create_app()`: settings, middleware, error handlers, database, HTTP client, routers |
| `app/api/` | HTTP only: routers (`v1/*.py`), dependency wiring (`deps.py`), router list (`router.py`) |
| `app/services/` | Business rules. Classes that receive repositories; raise `AppError` subclasses |
| `app/repositories/` | All database queries (one class per table) |
| `app/db/` | ORM models, `DatabaseManager` (engine and sessions), seed data |
| `app/schemas/` | Pydantic request/response models |
| `app/core/` | Settings, logging, exceptions, error handlers, middleware |
| `app/domain/` | Enums and constants shared by every module |
| `app/faults/` `telemetry/` `runner/` `ml/` | Research modules with base classes and contracts |

## Sync and async

* Endpoints that only use the database are plain `def`: FastAPI runs them in a worker thread, so blocking SQLAlchemy calls never freeze the server.
* `GET /health/ready` is `async def`: it checks Prometheus and Jaeger concurrently with `httpx.AsyncClient` and runs the blocking database check with `run_in_threadpool`.

## Configuration

Environment variables with prefix `RCA_` or `backend/.env` (see `.env.example`): `RCA_DATABASE_URL`, `RCA_PROMETHEUS_URL`, `RCA_JAEGER_URL`, `RCA_CORS_ORIGINS` (JSON list), `RCA_LOG_LEVEL`, `RCA_ENVIRONMENT`.

The database is created on start-up (`create_all`) and seeded with the demo's 18 services. When the schema stabilises, switch to Alembic migrations.
