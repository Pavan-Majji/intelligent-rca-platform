# Signals We Will Collect

**Owner:** Manideep  |  **Status:** Week 1 draft, names marked **(verify)** are checked against the running demo in Week 2.

This document lists every signal the platform collects from the OpenTelemetry Demo (v3.1.0), where it comes from, and how it maps to our dataset. One dataset sample is one `(run_id, candidate_service)` pair, so every signal below is computed **per service, inside the run window**.

## 0. Ground rules (from `docs/team-prompt.md`)

1. **Observe only.** We read the demo through Prometheus, Jaeger and logs. We never edit `env/opentelemetry-demo/`.
2. **No invented names.** A metric or attribute name enters code only after it appears in the output of `GET /api/v1/label/__name__/values` (Prometheus) or the Jaeger services list. Until then it is marked **(verify)**.
3. **One place for queries.** All PromQL strings and attribute names live in `telemetry/queries.py` as named constants.
4. **UTC only.** All windows use the `start` / `end` returned by the fault script, ISO 8601 with `Z`.
5. **Leakage rule.** Fault type, target service, label and decoy marker never appear in features or in `changes.csv`.
6. **Zero data is a failure.** An exporter that saves 0 rows must raise `ExportError`.

## 1. Candidate services (root-cause candidates)

18 services. Infrastructure containers (collector, Jaeger, Prometheus, Grafana, OpenSearch, flagd, load generator) are never candidates or fault targets.

`frontend-proxy`, `frontend`, `checkout`, `cart`, `product-catalog`, `recommendation`, `shipping`, `accounting`, `fraud-detection`, `ad`, `currency`, `email`, `payment`, `quote`, `image-provider`, `valkey-cart`, `astronomy-db`, `kafka`

Telemetry service names must match the catalogue (`backend/app/db/seed_data/services.json`). Unknown names are mapped or rejected explicitly, never dropped silently.

## 2. Metrics (Prometheus, `http://localhost:9090`)

**Resolution warning.** Application and spanmetrics series arrive about every **60 s**; container/Docker-stats series about every **10 s** **(verify with sample timestamps)**. A 5-minute window holds only about 5 application points, so:

- use `rate(...[2m])` or longer (`[1m]` can return nothing),
- use `step=60` for application metrics in `query_range`.

The service label is **`service_name`** **(verify)**. Retention is 7 days.

| Signal | Candidate metric (from demo dashboards) | Query pattern | Status |
|---|---|---|---|
| Request rate | `traces_span_metrics_calls_total` | `sum by (service_name) (rate(traces_span_metrics_calls_total[2m]))` | verify |
| Error rate | `traces_span_metrics_calls_total` with `status_code="STATUS_CODE_ERROR"` | `sum by (service_name) (rate(traces_span_metrics_calls_total{status_code="STATUS_CODE_ERROR"}[2m]))` divided by request rate | verify the `status_code` label first |
| Latency p50 | `traces_span_metrics_duration_milliseconds_bucket` | `histogram_quantile(0.50, sum by (le, service_name) (rate(traces_span_metrics_duration_milliseconds_bucket[2m])))` | verify |
| Latency p95 | same | same with `0.95` | verify |
| Latency p99 | same | same with `0.99` | verify |
| Mean latency (cross-check) | `..._duration_milliseconds_sum` / `_count` | `rate(sum[2m]) / rate(count[2m])` | verify |
| HTTP server latency | `http_server_request_duration_seconds_bucket/_count` | per service where exposed | verify |
| CPU | `process_cpu_seconds_total` (app) and Docker-stats container CPU | `rate(process_cpu_seconds_total[2m])` | verify; container metric name to be listed |
| Memory | Docker-stats container memory | name to be taken from Prometheus | verify |
| Restarts / uptime | `process_uptime_seconds_total` (a reset signals a restart) | detect drops in uptime inside the window | verify |
| Datastore health | `redis_*` (valkey-cart); Postgres, Kafka, nginx receiver metrics | list from Prometheus | verify |

**Restart fallback.** If no Prometheus metric exposes container restarts, use `docker inspect --format '{{.RestartCount}}' <container>` before and after the window and record the difference.

### Metric inventory (fill in Week 2)

```bash
curl "http://localhost:9090/api/v1/label/__name__/values"
```

Paste the relevant names here, with the date and demo version, and delete the **(verify)** marks as each is confirmed.

## 3. Logs

Two possible sources (decision **D2**, settle with Pavan and the guide in Week 2):

| Source | Detail | Notes |
|---|---|---|
| OpenSearch (recommended for the dataset) | index `otel-logs-<date>` **(verify exact name)** | structured, timestamps and service names; host port is random, set `RCA_OPENSEARCH_URL` from `docker compose port opensearch 9200` |
| `docker logs --since/--until <container>` | plain text, stdout only | rotated (about 5 MB x 2 files per container); use for quick manual checks |

Signals derived per service and window:

- count of **ERROR** log lines
- count of **WARN** log lines
- (optional) count of distinct error messages

## 4. Traces (Jaeger, via Envoy)

Jaeger keeps **at most 25,000 traces in memory** and loses everything on restart, so traces are exported **immediately after every run**.

- Services list: `GET http://localhost:8080/jaeger/ui/api/services`
- Traces: `GET http://localhost:8080/jaeger/ui/api/traces?service=<name>&start=<us>&end=<us>&limit=1000` (times in Unix microseconds, **verify**)

Signals derived per service and window:

| Signal | Meaning |
|---|---|
| Span count | number of spans the service produced |
| Span duration (mean, p95) | how slow the service's own spans are |
| Failed spans / failed calls | spans with an error status or error tag |
| Failed-call ratio | failed spans divided by total spans |

One JSON file per run is saved; zero traces means a failed run.

## 5. Dependencies (service call graph)

Derived from real traces: a child span in service B under a parent span in service A means A calls B. The starting graph (from compose and source, **to be confirmed with real traces in Week 2**):

| Service | Calls |
|---|---|
| frontend-proxy | frontend, image-provider |
| frontend | ad, cart, checkout, currency, product-catalog, recommendation, shipping |
| checkout | cart, currency, email, kafka, payment, product-catalog, shipping |
| cart | valkey-cart |
| product-catalog | astronomy-db |
| recommendation | product-catalog |
| shipping | quote |
| accounting, fraud-detection | consume from kafka |

Dependency-based features (for example in-degree, out-degree, and the error rate of a service's downstream callees) let the model tell a root cause apart from a victim. These are computed inside the run window only.

## 6. Change events (`changes.csv`)

Software-change evidence is central to our research question: *does change evidence improve root-cause ranking?* Events record deployments, configuration changes and restarts with a timestamp, the service affected and a version string.

- Written by the **fault/change logger** (Teja's layer), never by models or notebooks.
- Timestamps in UTC.
- **Must not contain** fault type, target service label, label fields or the decoy marker (leakage rule).
- Exact columns are defined in `docs/contracts.md`; this document does not redefine them. **(Check the contract section before coding the feature.)**

Candidate features: whether a change touched the service inside the window, time since the last change, and number of changes in the preceding period.

## 7. From signals to features

| Group | Per `(run_id, service)` feature examples |
|---|---|
| Metrics | mean / max request rate, error rate, p50 / p95 / p99 latency, CPU, memory, restarts |
| Logs | error count, warning count |
| Traces | span count, mean / p95 duration, failed-call ratio |
| Dependencies | in-degree, out-degree, downstream error rate |
| Change events | changed in window (0/1), time since last change |

Each feature is computed as a **deviation from the normal window** of the same run length, so a fault window is compared with a normal baseline (decision **D1**: at least 5 minutes of fault plus an equal normal window).

Never used as features: `run_id`, fault type, target service, label, decoy marker.

## 8. Open items for Week 2

- [ ] Run the metric-name listing and replace every **(verify)** with a confirmed name or a correction
- [ ] Confirm the `status_code` label value for errors
- [ ] Confirm the `service_name` label and that all 18 services appear
- [ ] Confirm Docker-stats CPU, memory and restart metric names
- [ ] Confirm the Jaeger time unit and the OpenSearch index name
- [ ] Settle D2 (logs source) with Pavan
- [ ] Move all confirmed queries into `telemetry/queries.py`
