# Contracts between members

Fixed early so that Teja's fault scripts, Manideep's exporters, Pavan's runner and Ananya's models fit together. Change only with the agreement of all four members. Dataset columns are frozen after 21 Jan 2027 (section 8).

> The code layout differs from blueprint section 9.2: everything server-side is inside `backend/app/` (`faults/`, `telemetry/`, `runner/`, `ml/`), everything browser-side inside `frontend/`. Command and function names below are the current ones.

## 1. Identifiers and time

- `run_id`: `R0001`, `R0002`, ... (letter R plus at least four digits). Pattern: `^R\d{4,}$`
- Service names: exactly as in `backend/app/db/seed_data/services.json` (also `GET /api/v1/services`)
- Timestamps: **UTC**, ISO 8601, for example `2026-12-23T10:15:00Z`

## 2. Run folder layout

Created by `app.runner.RunFolder`; folder is `runs/R0001/` at the repository root.

```
runs/R0001/
  meta.json      run id, fault type, target, window start/end     (Pavan)
  changes.csv    every config change or deployment                (Teja)
  label.json     true root-cause service, decoy marker            (Teja)
  metrics.csv    time, service, metric, value                     (Manideep)
  traces.json    traces for the time window                       (Manideep)
  logs/          service logs for the time window                 (Manideep)
```

A run is complete only when all of these exist and are non-empty (`RunFolder.is_complete()`), and `runs/run_log.csv` records `status=ok` (all 240 campaign runs `R0001`–`R0240` completed `ok`).

## 3. Fault script (Teja)

Implement a subclass of `app.faults.base.FaultInjector` (`inject(target)` and `undo(target)`), decorate it with `@default_registry.register`, and import its module in `app/faults/__init__.py`. Run from `backend/`:

```
python -m app.faults.inject --fault TYPE --target SERVICE --duration SECONDS
```

- Prints one JSON object: `{"ok": true, "fault": ..., "target": ..., "start": ..., "end": ...}`
- `undo` always runs, even if the wait is interrupted.
- Exit codes: 0 success, 1 failure, 2 fault type not implemented yet.
- Fault types (`app.domain.enums.FaultType`): `service_crash`, `db_cache_failure`, `network_delay`, `api_timeout`, `config_error`, `bad_deployment`.
- Duration limits: 30 to 3600 seconds.

## 4. Exporters (Manideep)

Subclass `app.telemetry.base.TelemetryExporter` (`name`, `export(start, end, out_dir) -> int`). Return the number of rows or files saved. **Zero means the run failed**; `run_exporters(...)` raises `ExportError` in that case.

## 5. Model output (Ananya)

- Ranking per run and model: `run_id, service, score, rank`. Send it with `POST /api/v1/incidents/{run_id}/ranking` (ranks are computed by the API: score descending, name ascending for ties).
- SHAP JSON per run: top 5 features of the top 3 services, in plain words.

## 6. Leakage rule

Fault type, target, label fields and the decoy marker **never** enter features or `changes.csv`.

## 7. Problem formulation

1. One sample = one (run, service) pair
2. Label = 1 if the service is the injected root cause, else 0
3. Ranking = sort model scores per run
4. Split = by run ID (about 70/30, or 5-fold GroupKFold)
5. Judged by Top-1, Top-3 and MRR against two baselines

## 8. Dataset freeze

After **21 Jan 2027** dataset columns change only with the guide's approval and become dataset v2.
