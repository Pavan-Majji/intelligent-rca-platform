# API reference

Base URL: `http://127.0.0.1:8000/api/v1`. Interactive docs: `/docs` (Swagger) and `/redoc`. All timestamps are UTC.

## Endpoints

| Method | Path | Purpose | Success |
|---|---|---|---|
| GET | `/health` | Liveness: process is up | 200 |
| GET | `/health/ready` | Readiness: database (required), Prometheus, Jaeger (optional) | 200 `ready`/`degraded`, 503 `unavailable` |
| GET | `/services?skip&limit&q` | Paginated service catalogue, `q` = name contains | 200 |
| GET | `/services/{name}` | One service | 200 / 404 |
| GET | `/experiments?skip&limit&status&fault_type&target_service` | Experiments, newest first | 200 |
| POST | `/experiments/run` | Queue an experiment | 202 / 422 |
| GET | `/experiments/{run_id}` | One experiment | 200 / 404 |
| GET | `/incidents/{run_id}/ranking?model=` | Ranked root causes (latest model unless `model` given) | 200 / 404 |
| POST | `/incidents/{run_id}/ranking` | Store a model's ranking (used by the ML pipeline) | 201 / 404 / 422 |
| GET | `/dashboard/summary` | Counts and recent experiments | 200 |

`/health` and `/health/ready` are also available without the prefix (for Docker and Kubernetes probes).

## Examples

Queue an experiment:

```bash
curl -X POST http://127.0.0.1:8000/api/v1/experiments/run \
  -H "Content-Type: application/json" \
  -d '{"fault_type": "network_delay", "target_service": "cart", "duration_seconds": 120}'
```
```json
{"run_id": "R0001", "fault_type": "network_delay", "target_service": "cart",
 "duration_seconds": 120, "status": "queued", "created_at": "2026-12-10T07:40:49Z",
 "started_at": null, "finished_at": null}
```

Store a ranking (ranks are computed by the API):

```bash
curl -X POST http://127.0.0.1:8000/api/v1/incidents/R0001/ranking \
  -H "Content-Type: application/json" \
  -d '{"model_name": "xgb_ranker", "entries": [{"service": "cart", "score": 0.91}, {"service": "payment", "score": 0.20}]}'
```

## Lists

List endpoints return `{"items": [...], "total": N, "skip": 0, "limit": 20}`. `limit` is 1-100 (default 20).

## Errors

Every error has the same body:

```json
{"error": {"code": "not_found", "message": "Experiment 'R9999' does not exist.",
           "details": null, "request_id": "a1b2c3d4e5f6"}}
```

| Status | `code` | Meaning |
|---|---|---|
| 404 | `not_found` | Resource does not exist |
| 409 | `conflict` | Request conflicts with current state |
| 422 | `request_validation_error` | Body or query is malformed (`details` lists fields) |
| 422 | `validation_error` | Well-formed but breaks a rule (unknown service, duplicate service in ranking) |
| 503 | `dependency_unavailable` | Required dependency down |
| 500 | `internal_error` | Unexpected error (see logs with the `request_id`) |

Every response carries `X-Request-ID` (send your own to trace a call) and `X-Process-Time-Ms`.
