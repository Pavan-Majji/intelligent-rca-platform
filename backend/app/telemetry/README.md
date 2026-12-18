# app/telemetry

Exporters (Manideep) and the connection check.

* `base.py`: `TelemetryExporter` contract and `run_exporters()` (zero rows = failure)
* `metrics_exporter.py`: `PrometheusMetricsExporter` writes `metrics.csv` (`time,service,metric,value`)
* `traces_exporter.py`: `JaegerTracesExporter` writes `traces.json` (deduplicated, one file per run)
* `logs_exporter.py`: `OpenSearchLogsExporter` (`logs/<service>.jsonl`) and `DockerLogsExporter` (`logs/<service>.log`)
* `factory.py`: `build_exporters(settings, client)` returns the three exporters for the runner
* `queries.py`: every PromQL string and demo attribute name (one place to fix a rename)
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
