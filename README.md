# Intelligent RCA Platform

**Intelligent Root Cause Analysis for Software Failures** | Batch B-12 | B.Tech Major Project 2026-27 | Department of CSE

Inject controlled faults into a microservice system, collect its telemetry, and learn to **rank which service is the real root cause and explain why**. Research question: *does software-change evidence improve root-cause ranking?*

| | |
|---|---|
| **Guide** | Mr. R. Phani Kishore, Assistant Professor, Dept. of CSE |
| **Base paper** | MHP-RCA, *Information and Software Technology*, vol. 189, 2026, article 107938 |
| **Models** | Random Forest, XGBoost Classifier, XGBRanker, SHAP explanations |
| **Evaluation** | Top-1, Top-3, MRR, ablation study |
| **Final review** | Sat 20 Feb 2027 |

## Team

| Member | Main responsibility |
|---|---|
| Majji Pavan (Team Lead) | Environment, experiment runner, API, dashboard, final report and PPT |
| Kethavathu Teja Durga Naik | Fault injection, change-event logger, labels, evaluation |
| Muppalla Manideep Sai | Telemetry exporters, run loader, features, dataset, ablation |
| Nidumolu Ananya | Literature review, metrics, models, SHAP, SRS and use case diagram |

## Architecture

```
                 +----------------------------- backend/ (FastAPI) ------------------------------+
                 |  faults/   telemetry/   runner/   ml/        api/ -> services/ -> repositories/ |
OpenTelemetry    |     |          |           |       |              |                |           |
Demo (env/) <----+-----+----------+-----------+       +--------------+----> db/ (SQLite)          |
  Prometheus,    +-----------------------------------------------------------------+---------------+
  Jaeger, flagd                                                                      |  REST /api/v1
                                                                         frontend/ (React + Vite)
```

* The **OpenTelemetry Demo** is the target system. It is used as-is and never edited.
* The **backend** owns everything that runs on the server: the REST API and the research modules (fault injection, telemetry export, experiment runner, ML).
* The **frontend** is a separate React app that only talks to the backend through `/api/v1`.

Details: [`docs/architecture.md`](docs/architecture.md). API reference: [`docs/api.md`](docs/api.md).

## Repository layout

```
intelligent-rca-platform/
├── backend/                 Python / FastAPI (everything server-side)
│   ├── app/
│   │   ├── main.py          application factory; connects every module
│   │   ├── core/            settings, logging, errors, middleware
│   │   ├── domain/          enums and constants shared everywhere
│   │   ├── db/              ORM models, session manager, seed data
│   │   ├── schemas/         request/response models (Pydantic)
│   │   ├── repositories/    database queries
│   │   ├── services/        business logic
│   │   ├── api/             routers: v1/health, services, experiments, incidents, dashboard
│   │   ├── faults/          fault injection            (Teja)
│   │   ├── telemetry/       metrics/traces/logs export (Manideep)
│   │   ├── runner/          experiment runner, run folders (Pavan)
│   │   └── ml/              metrics, models, SHAP      (Ananya)
│   └── tests/
├── frontend/                React / Vite (everything the browser runs)
│   └── src/
│       ├── app/             root component, routes, providers
│       ├── config/          env and route table
│       ├── layouts/         MainLayout, Sidebar, Topbar
│       ├── components/      shared UI: Button, Card, DataTable ...
│       ├── features/        one folder per module: dashboard, experiments,
│       │                    incidents, services, settings, health
│       ├── hooks/           reusable effects: useAsync, useInterval ...
│       ├── services/api/    API client and one file per endpoint group
│       ├── utils/  styles/  test/
├── env/                     OpenTelemetry Demo (added locally) + start/stop scripts
├── data/   runs/            datasets and run folders (not committed)
├── docs/                    contracts, architecture, API, weekly log, blueprint
└── docker-compose.yml       runs backend + frontend in containers
```

All paths inside the code are relative to the file or the repository, so the project works on Windows, Linux and Mac from any folder.

## Quick start

**Prerequisites:** Git, Python 3.11+, Node.js 20+, Docker Desktop (Windows: WSL 2, 16 GB RAM recommended; create `.wslconfig` with `memory=12GB`).

```bash
# 1. Backend  ->  http://127.0.0.1:8000/docs
cd backend
python -m venv .venv
#   Windows: .venv\Scripts\activate      Linux/Mac: source .venv/bin/activate
pip install -r requirements-dev.txt
uvicorn app.main:app --reload --port 8000

# 2. Frontend (new terminal)  ->  http://localhost:5173
cd frontend
npm install
npm run dev
```

**Target system (optional until Week 2):** add the demo under `env/opentelemetry-demo/` and run `./env/start-demo.sh` (Windows: `.\env\start-demo.ps1`). See [`env/README.md`](env/README.md). Without it the dashboard shows Prometheus and Jaeger as "down" (degraded), and everything else works.

**Everything in containers:** `docker compose up --build`, then open http://localhost:3000.

## Everyday commands

| Task | Command |
|---|---|
| Backend tests | `cd backend && pytest` |
| Backend lint / format | `ruff check .` / `ruff format .` |
| Frontend tests | `cd frontend && npm test` |
| Frontend lint / format | `npm run lint` / `npm run format` |
| Production build | `npm run build` |
| Fault script | `cd backend && python -m app.faults.inject --fault network_delay --target cart --duration 120` |

## Configuration

Backend settings are environment variables with the prefix `RCA_` (or `backend/.env`; see `backend/.env.example`). Frontend settings use `VITE_` variables (see `frontend/.env.example`). Nothing secret is committed.

## Working method

Branches, commit messages and reviews: [`CONTRIBUTING.md`](CONTRIBUTING.md). Shared file formats and function signatures: [`docs/contracts.md`](docs/contracts.md). Weekly progress: [`docs/weekly_log.md`](docs/weekly_log.md).

## Acknowledgements

Target system: [OpenTelemetry Demo](https://github.com/open-telemetry/opentelemetry-demo) (Apache-2.0).
