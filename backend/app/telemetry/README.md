# app/telemetry

Exporters (Manideep) and the connection check.

* `base.py`: `TelemetryExporter` contract and `run_exporters()` (zero rows = failure)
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
