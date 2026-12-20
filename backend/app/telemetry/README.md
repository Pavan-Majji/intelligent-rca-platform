# app/telemetry

Exporters (Manideep) and the connection check.

* `base.py`: `TelemetryExporter` contract and `run_exporters()` (zero rows = failure)
* `metrics_exporter.py`: `PrometheusMetricsExporter` writes `metrics.csv` (`time,service,metric,value`)
* `traces_exporter.py`: `JaegerTracesExporter` writes `traces.json` (deduplicated, one file per run)
* `logs_exporter.py`: `OpenSearchLogsExporter` (`logs/<service>.jsonl`) and `DockerLogsExporter` (`logs/<service>.log`)
* `factory.py`: `build_exporters(settings, client)` returns the three exporters for the runner
* `queries.py`: every PromQL string and demo attribute name (one place to fix a rename)
* `run_loader.py`: `load_run(run_dir)` reads one run folder into pandas tables (`metrics`, `spans`, `logs`, `changes`) plus `meta` and `label`
* `audit_runs.py`: checks run folders (pilot runs) and re-exports failed files (`--repair`)
* `sample_export.py`: hand-run export of one window to `data/samples/` (also `--discover`)
* `doctor.py`: checks that the OpenTelemetry Demo is reachable and producing data

```bash
cd backend
python -m app.telemetry.doctor          # table
python -m app.telemetry.doctor --json   # for scripts and the runner
```

Endpoints used (all configurable with `RCA_*` variables, see `backend/.env.example`):

| What | Default URL |
|---|---|
| Shop, Grafana, Jaeger, load generator, flags (through Envoy) | `http://localhost:8080` |
| Prometheus | `http://localhost:9090` (the only monitoring tool with a fixed host port) |
| Jaeger API | `http://localhost:8080/jaeger/ui/api/...` |

See `docs/otel-demo-integration-guide.md` for the full procedure.

## How the runner calls the exporters

```python
from app.telemetry.base import run_exporters
from app.telemetry.factory import build_exporters, export_client

with export_client() as client:
    exporters = build_exporters(settings, client)
    counts = run_exporters(exporters, window_start, window_end, folder.root)
# {"metrics": 1234, "traces": 87, "logs": 4021}; ExportError if any count is zero
```

* `window_start` and `window_end` must be timezone-aware UTC datetimes (naive ones raise `ValueError`).
* Call it right after the window: Jaeger keeps traces in memory only (at most 25,000).
* Logs come from OpenSearch when `RCA_OPENSEARCH_URL` is set, otherwise from `docker logs` (decision D2).
* Metrics that return no rows are listed in `PrometheusMetricsExporter.empty_queries` (usually a wrong name).

## Manual sample

```bash
cd backend
python -m app.telemetry.sample_export --discover     # list the real names first
python -m app.telemetry.sample_export --minutes 10   # export the last 10 minutes
```

## Loading a run into pandas

```python
from pathlib import Path
from app.telemetry.run_loader import list_run_ids, load_run

for run_id in list_run_ids(Path("runs")):
    run = load_run(Path("runs") / run_id)
    run.metrics   # time, service, metric, value
    run.spans     # trace_id, span_id, parent_span_id, service, operation, start_time, duration_ms, is_error
    run.logs      # time, service, level, message, source
    run.changes   # time, service, change_type, old_version, new_version
    run.meta      # RunMeta (window, fault type, target)
    run.label     # ground truth: never use it as a feature
```

* All times are timezone-aware UTC. `load_run` raises `RunLoadError` naming the file that is wrong.
* `spans` merges Jaeger v1 and v3 (OTLP) shapes and drops duplicate `(trace_id, span_id)` rows.
* Log levels come from the severity field when there is one, otherwise from the first level word in the message (`UNKNOWN` if none).
* The message, severity and service fields of OpenSearch documents are candidates in `queries.py` (verify with `--discover`).

## Checking run folders (pilot runs)

```bash
cd backend
python -m app.telemetry.audit_runs --expected 20            # report only
python -m app.telemetry.audit_runs --expected 20 --repair   # re-export failed files
```

* `FAIL` = the run cannot be loaded or a file is missing/empty; `WARN` = it loads but looks suspicious (partial traces, lost parent spans, no change events). Exit code 0 only if every expected run is OK.
* `--repair` re-runs the exporters for the window in `meta.json`, only for files that failed. Files that passed are never touched. `meta.json`, `changes.csv` and `label.json` are reported, not repaired; a run without a valid `meta.json` must be re-run.
* Prometheus keeps 7 days of metrics, but Jaeger keeps traces in memory only, so traces can only be repaired while Jaeger has not restarted.
