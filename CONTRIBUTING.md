# Contributing (team working method)

Coding rules, folder rules and data-integrity rules are in [`docs/team-prompt.md`](docs/team-prompt.md). Read it first; use it as the review checklist and as the prompt for AI assistants.

## Branches
- `main` always works and passes CI. Do not push broken code to it.
- One short-lived branch per task: `<name>/<topic>`, for example `teja/fault-scripts`, `manideep/exporters`, `ananya/metrics`, `pavan/runner`.
- Open a pull request into `main`. One other member reviews. Merge, then delete the branch.
- If the guide prefers direct commits, follow the guide and update this file.

## Commits
- Commit often, from your own GitHub account. Work counts only if it is committed before the Thursday review starts.
- Message format: `type(scope): short summary`
  - types: `feat`, `fix`, `docs`, `test`, `refactor`, `chore`
  - example: `feat(faults): add network delay inject and undo`
- One logical change per commit.

## Never commit
- Contents of `runs/` and `data/` (large). Share them through the team drive.
- Secrets, passwords, `.env` files. Use `.env.example` instead.
- Edits inside `env/opentelemetry-demo/`. The demo is a black box; edits would change fault labels and break the dataset.

## Code rules
- **Backend (Python 3.11+):** type hints on public functions, docstrings on modules/classes/public functions, PEP 8 via `ruff`. Follow the layers: `api` -> `services` -> `repositories` -> `db`. Routers never touch the database directly.
- **Frontend (React):** one folder per feature under `src/features/`; shared UI in `src/components/`; effects in `src/hooks/`; API calls only in `src/services/api/`. Import with the `@/` alias, never `../../..`.
- Shared formats and signatures follow [`docs/contracts.md`](docs/contracts.md).
- Add a test for anything another member's code depends on.
- Before opening a pull request run: `cd backend && ruff check . && ruff format --check . && pytest` and `cd frontend && npm run lint && npm run format:check && npm test && npm run build`.

## Adding a module
- **Backend:** schema in `schemas/`, query in `repositories/`, logic in `services/`, router in `api/v1/`, then one `include_router` line in `api/router.py`. See [`docs/architecture.md`](docs/architecture.md).
- **Frontend:** new folder in `src/features/<name>/` (`pages/`, `components/`, `hooks/`), one API file in `src/services/api/`, one entry in `src/config/routes.js` and one `<Route>` in `src/app/AppRoutes.jsx`.

## Weekly rhythm
- Wednesday first 15 minutes: stand-up (what I finish by Thursday, what I need from others).
- Thursday: finish, commit, push, then live review with the guide.
- After the review add one row to [`docs/weekly_log.md`](docs/weekly_log.md).
