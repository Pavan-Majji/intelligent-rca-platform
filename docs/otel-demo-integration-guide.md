# OpenTelemetry Demo: Integration Guide (Weeks 2-3)

Everything about the demo in one place: what is inside the zip, what to install, how it connects to our repository, how to check it, and exactly who does what until the **Week 3 review (Thu 24 Dec 2026)**.

Facts below were read from the demo source (version 3.1.0). Items marked **(verify)** are standard behaviour or inference that nobody has run yet; confirm them in Week 2 and write the result in `docs/setup.md`.

---

## 1. Goal and definition of "done" (end of Week 3)

By the Week 3 review the following must work **on two laptops**, end to end:

| # | Acceptance test | Owner | How to prove it |
|---|---|---|---|
| 1 | Demo starts with one script and stays healthy | Pavan | `docker compose ps` all running; `python -m app.telemetry.doctor` exits 0 |
| 2 | Every signal we need exists and has a tested query | Manideep | `docs/signals.md` filled, one query per metric |
| 3 | All six faults inject and undo through one command | Teja | `python -m app.faults.inject ...` prints JSON for each fault type |
| 4 | Exporters save a non-empty metrics file, traces file and logs for a time window | Manideep | `run_exporters(...)` returns counts greater than 0 |
| 5 | The runner performs one full run and saves a complete folder | Pavan | `RunFolder("runs", "R0001").is_complete()` is `True` |
| 6 | Dashboard shows the connection state | Pavan | Dashboard "System health": Database, Prometheus, Jaeger all **Up** |

If any item slips, everything after it slips (blueprint 10.2). Escalate on **Wednesday stand-up**, not on Thursday.

---

## 2. What is inside the demo zip

### 2.1 What it is
"Astronomy Shop": a web store made of about 20 microservices in many languages. Every service already sends **traces, metrics and logs** with OpenTelemetry. Observability tools and a **fault switchboard (feature flags)** are included. We use it as a black box: we break it from outside and watch it.

### 2.2 Important folders and files

| Path | What it is | Do we touch it? |
|---|---|---|
| `compose.yaml` | Core shop: all application services, flagd, collector | **No** (read only) |
| `compose.full.yaml` | Adds Kafka, accounting, fraud-detection | No |
| `compose.observability.yaml` | Adds Jaeger, Prometheus, Grafana, OpenSearch, OpAMP | No |
| `compose.extras.yaml` | Empty (comments only) | No |
| `compose.agent/profiling/tests.yaml` | AI agent, profiling, demo's own tests | **Not used** |
| `.env` | Versions, ports, service addresses | Read only |
| `.env.override` | Demo's own local-override file (comments only) | Do not change |
| `src/<service>/` | Source code of each service | Read only |
| `src/flagd/demo.flagd.json` | The 22 failure flags (the fault switchboard) | Changed **only** through the flag API (section 9) |
| `src/otel-collector/*.yml` | Collector pipelines | Read only |
| `src/prometheus/prometheus-config.yaml`, `src/jaeger/config.yml`, `src/grafana/` | Tool configs and pre-built dashboards | Read only |
| `Makefile` | Official start/stop (`make start`) | Our scripts copy what it does |

### 2.3 How data flows

```
 load-generator (Locust) --HTTP--> frontend-proxy (Envoy :8080) --> frontend --gRPC/HTTP--> services
                                                                                               |
 every service --OTLP (traces, metrics, logs)--> otel-collector                                |
      (collector also reads Docker stats, Redis, Postgres, Kafka, nginx)                      |
 otel-collector --traces--> Jaeger (memory)                                                    |
                --metrics-> Prometheus (OTLP receiver)   <-- spanmetrics: traces -> metrics    |
                --logs----> OpenSearch                                                         |
 Grafana reads Prometheus + OpenSearch + Jaeger; flagd + flagd-ui hold the failure flags <------+
```

### 2.4 The application services (who calls whom)
This is also the seed of our catalogue (`backend/app/db/seed_data/services.json`, `GET /api/v1/services`). Derived from compose and source code; **confirm with real traces in Week 2**.

| Service | Language | Calls |
|---|---|---|
| frontend-proxy (Envoy) | Envoy | frontend, image-provider |
| frontend | TypeScript (Next.js) | ad, cart, checkout, currency, product-catalog, recommendation, shipping |
| checkout | Go | cart, currency, email, kafka, payment, product-catalog, shipping |
| cart | .NET | valkey-cart |
| product-catalog | Go | astronomy-db (PostgreSQL) |
| recommendation | Java | product-catalog |
| shipping | Rust | quote |
| accounting, fraud-detection | .NET, Kotlin | consume from kafka |
| ad, currency, email, payment, quote, image-provider | Java, C++, Ruby, Node.js, PHP, nginx | (leaf services) |
| valkey-cart, astronomy-db, kafka | datastores / broker | |

The 18 services above are the candidates for "root cause" in our research. Other containers (collector, Jaeger, flagd...) are infrastructure and are never fault targets.

### 2.5 The monitoring stack (what each tool really is)

| Tool | Role | Facts from the config that matter to us |
|---|---|---|
| **OpenTelemetry Collector** | Receives all telemetry, forwards it | Also generates metrics from spans (`span_metrics`), reads Docker stats (every container's CPU/memory), Redis, Postgres, Kafka, nginx |
| **Prometheus** | Metrics database | Receives metrics through its OTLP endpoint; retention **7 days**; default resolution **60 s** |
| **Jaeger v2** | Trace store and UI | **In memory, maximum 25,000 traces, everything is lost on restart.** Base path `/jaeger/ui` |
| **OpenSearch** | Log store | Index `otel-logs-YYYY-MM-DD`; security disabled; **host port not fixed** |
| **Grafana** | Dashboards | Pre-built dashboards (Demo, Spanmetrics, APM, Linux, Postgres, Valkey, Collector...); anonymous access enabled |
| **flagd + flagd-ui** | Feature flags (fault switchboard) | flagd reads `src/flagd/demo.flagd.json`; flagd-ui edits it and offers a small HTTP API |
| **Load generator (Locust)** | Fake customers | Autostarts, 5 users by default, mix of browsing, cart and checkout |
| **Envoy (frontend-proxy)** | Single entry point | Routes `/`, `/jaeger/`, `/grafana/`, `/loadgen/`, `/feature`, `/images/` |

### 2.6 Which addresses are fixed on your laptop

Compose publishes most ports **without a fixed host port**, so Docker picks a random one. Use the Envoy paths.

| What | Use this URL | Fixed? |
|---|---|---|
| Web store | http://localhost:8080 | Yes |
| Jaeger UI and API | http://localhost:8080/jaeger/ui (API: `/jaeger/ui/api/...`) | Yes (via Envoy) |
| Grafana | http://localhost:8080/grafana/ | Yes (via Envoy) |
| Load generator UI | http://localhost:8080/loadgen/ | Yes (via Envoy) |
| Feature flags UI | http://localhost:8080/feature/ | Yes (via Envoy) |
| Prometheus | http://localhost:9090 | Yes (the only tool published on a fixed port) |
| OpenSearch, flagd-ui, others | find with `docker compose port <service> <container-port>` | No |
| Envoy admin | http://localhost:10000 | Yes (do not expose to others) |

Our code never hard-codes these; they are settings: `RCA_DEMO_BASE_URL`, `RCA_PROMETHEUS_URL`, `RCA_JAEGER_URL`, `RCA_OPENSEARCH_URL`.

---

## 3. What to install (and what NOT to install)

### Install on each laptop
| Software | Version | Why |
|---|---|---|
| Docker Desktop (Windows: with **WSL 2** backend) | current | Runs the whole demo |
| Git | any recent | Repository |
| Python | 3.11 or newer | Backend, fault scripts, exporters |
| Node.js | 20 or newer | Dashboard |

### Do NOT install separately
Grafana, Jaeger, Prometheus, OpenSearch, Kafka, PostgreSQL, Valkey, the OpenTelemetry Collector, flagd. All are Docker images that Docker downloads by itself on the first start. Installing them on Windows would only create conflicts.

### Machine requirements
* Container memory limits in the compose files add up to about **8.3 GB** (core + full + observability). Use a 16 GB laptop.
* Windows: Docker Desktop (WSL 2) gets only half of your RAM by default. Create `C:\Users\<you>\.wslconfig`:
  ```
  [wsl2]
  memory=12GB
  processors=4
  ```
  then run `wsl --shutdown` and restart Docker Desktop.
* Free disk space: the first start downloads several GB of images (exact size not measured). Pre-pull on a good connection (section 5, step 3).

### Check the installation
```
docker --version
docker compose version
docker run --rm hello-world
python --version
git --version
```

---

## 4. Connecting the demo to our repository

```
intelligent-rca-platform/
├── env/
│   ├── opentelemetry-demo/        <- the zip content goes here (git-ignored, one copy per laptop)
│   ├── start-demo.sh / .ps1       <- same as the demo's "make start"
│   └── stop-demo.sh  / .ps1
├── backend/app/telemetry/doctor.py   <- connection check
└── runs/                          <- run folders written by the runner
```

1. Extract `opentelemetry-demo-main.zip`. Rename the inner folder `opentelemetry-demo-main` to **`opentelemetry-demo`** and put it in `env/`. This file must exist: `env/opentelemetry-demo/compose.yaml`.
2. Everybody uses the **same version** (3.1.0 from the zip). Do not run `git pull` inside the demo.
3. The demo and our platform are separate programs. They meet only over **HTTP** (Prometheus, Jaeger, Grafana, flag API) and the **Docker CLI** (stop/start containers). No code is shared or imported.

| Our module | Talks to the demo through |
|---|---|
| `app/telemetry/` exporters | Prometheus `/api/v1/query_range`, Jaeger `/jaeger/ui/api/traces`, logs (section 7) |
| `app/telemetry/doctor.py` | all of the above (read only) |
| `app/faults/` | flag API, `docker stop/start/restart`, network tools |
| `app/runner/` | calls faults and exporters, writes `runs/R0001/` |
| `app/api` `/health/ready` | Prometheus and Jaeger reachability (dashboard) |

---

## 5. First start, step by step (Pavan, then everyone)

1. **Place the demo** (section 4).
2. **Create `.wslconfig`** (Windows) and restart Docker Desktop.
3. **Pre-pull images** (saves time at the review):
   ```
   cd env/opentelemetry-demo
   docker compose --env-file .env --env-file .env.override -f compose.yaml -f compose.full.yaml -f compose.observability.yaml pull
   ```
4. **Start**:
   ```
   # repo root
   ./env/start-demo.sh          # Windows: .\env\start-demo.ps1
   ```
   Wait 2-5 minutes. The first start needs the internet.
5. **See all containers**: `cd env/opentelemetry-demo` then
   ```
   docker compose -f compose.yaml -f compose.full.yaml -f compose.observability.yaml ps
   ```
   All should be `running` (some `healthy`). Container names equal service names (`cart`, `checkout`, `jaeger`, ...). Anything `restarting` or `exited` is a problem (section 12).
6. **Record resources** (needed for `docs/setup.md`): `docker stats --no-stream` (memory and CPU per container) and note the total RAM/CPU of the laptop.
7. **Manual smoke test** (5 minutes):
   * http://localhost:8080 : browse, add a product to the cart, place an order.
   * http://localhost:8080/jaeger/ui : choose service `frontend`, **Find Traces**; open one trace and check it passes through several services.
   * http://localhost:8080/grafana/ : open the **Demo Dashboard** and **Spanmetrics** dashboards; graphs have data.
   * http://localhost:8080/loadgen/ : state is "running".
   * http://localhost:8080/feature/ : the flag list opens.
8. **Automatic check** (after 5 minutes of traffic):
   ```
   cd backend
   python -m app.telemetry.doctor
   ```
   Fix every **FAIL**. Read every **WARN** (it names the missing services). Save the output in `docs/setup.md`.
9. **Repeat on the second laptop** (Manideep's) on Thursday of Week 2.

### What the doctor checks
| Check | Required | Meaning |
|---|---|---|
| web store | yes | Envoy and frontend answer |
| prometheus | yes | `/-/ready` is 200 |
| jaeger | yes | trace API answers; lists services; names the missing ones |
| metrics per service | no | spanmetrics exist for each catalogue service |
| traffic | no | spans per second in the last 5 minutes is above 0 |
| load generator | no | Locust is running |
| grafana | no | health endpoint |
| flag api | no | flags readable (Teja confirms the URL, section 9) |
| logs (opensearch) | no | only when `RCA_OPENSEARCH_URL` is set |

---

## 6. Day-to-day operation

| Task | Command (from `env/opentelemetry-demo`, use the three `-f` files) |
|---|---|
| Start | `./env/start-demo.sh` or `.ps1` (repo root) |
| Stop, keep data | `./env/stop-demo.sh` |
| Full reset (clears stored data) | `docker compose ... down --remove-orphans --volumes` |
| Container list | `docker compose ... ps` |
| One container's logs | `docker logs --since 10m cart` |
| Resource use | `docker stats --no-stream` |
| Restart one service | `docker restart cart` |
| Find a random host port | `docker compose ... port opensearch 9200` |

A restart of the whole demo **deletes all traces** (Jaeger is in memory) and recreates containers. Never restart during a campaign.

---

## 7. What data we get, and what to watch out for

### 7.1 Metrics (Prometheus)
* Application metrics reach Prometheus about **every 60 seconds** (the SDK and spanmetrics defaults; check the sample timestamps in Prometheus **(verify)**). Container metrics (Docker stats), Redis, nginx, Postgres, Kafka are collected **every 10 seconds**. So an application metric has only about 5 points in a 5-minute fault window.
  * Use `rate(...[2m])` or longer. `[1m]` can hold a single sample and return nothing.
  * Use `step=60s` for application metrics in `query_range`.
  * This setting cannot be changed without editing the demo's compose or Prometheus files, so **decision D1** (section 13) is about fault length, not about changing the demo.
* Metric names seen in the demo's own dashboards (check in Prometheus before using **(verify)**): `traces_span_metrics_calls_total`, `traces_span_metrics_duration_milliseconds_bucket/_count/_sum`, `http_server_request_duration_seconds_bucket/_count`, `process_cpu_seconds_total`, `process_uptime_seconds_total`, `redis_*`. The service label is **`service_name`**.
* List everything that exists: `curl "http://localhost:9090/api/v1/label/__name__/values"`.
* Starting queries **(verify the `status_code` label in Prometheus first)**:
  ```
  request rate : sum by (service_name) (rate(traces_span_metrics_calls_total[2m]))
  error rate   : sum by (service_name) (rate(traces_span_metrics_calls_total{status_code="STATUS_CODE_ERROR"}[2m]))
  latency p95  : histogram_quantile(0.95, sum by (le, service_name) (rate(traces_span_metrics_duration_milliseconds_bucket[2m])))
  ```
* Range export: `GET http://localhost:9090/api/v1/query_range?query=<q>&start=<unix>&end=<unix>&step=60`.
* Retention is 7 days.

### 7.2 Traces (Jaeger)
* **Memory only, at most 25,000 traces; the oldest are dropped; a restart empties it.** Export traces **right after every run**, never at the end of the day.
* API (through Envoy): `GET http://localhost:8080/jaeger/ui/api/services` and
  `GET http://localhost:8080/jaeger/ui/api/traces?service=checkout&start=<microseconds>&end=<microseconds>&limit=1000`.
  Times are Unix **microseconds** **(verify)**.
* Each exporter call must pass the exact window; save one JSON file per run.

### 7.3 Logs
Two options (**decision D2**):
| Option | Pros | Cons |
|---|---|---|
| OpenSearch (index `otel-logs-<date>` **(verify the exact name)**) | structured, has timestamps and service names, kept after restarts of containers | host port is random: set `RCA_OPENSEARCH_URL` from `docker compose port opensearch 9200` |
| `docker logs --since/--until <container>` | no setup, container names are fixed | plain text, **rotated** (compose keeps about 5 MB x 2 files per container), only stdout |

Recommendation: OpenSearch for the dataset, `docker logs` for quick manual checks.

### 7.4 Traffic
Locust starts with 5 users and a 1-10 second wait between actions, so the shop sees about one request per second. The mix is: browse products (most), recommendations, ads, cart view, add to cart, and some checkouts. Some failure flags change the load generator too (`loadGeneratorFloodHomepage`). Keep the load settings **identical for all runs** and write them in `docs/setup.md`.

---

## 8. The fault switchboard: 22 built-in flags

All flags default to **off**. Candidate mapping to our six fault types (**Teja confirms in Week 2** by trying each by hand and watching Jaeger and Grafana):

| Our fault type | Built-in flag(s) | Needs something else |
|---|---|---|
| Service crash | none | `docker stop <service>` / `docker kill`, undo `docker start` |
| DB / cache failure | `recommendationCacheFailure`, `valkeyMemoryPressure`, `productCatalogLockContention` | or stop `valkey-cart` / `astronomy-db` |
| Network delay | none | add delay inside the container's network (section 9.2) |
| API timeout / slowness | `imageSlowLoad` (5s, 10s), `intlShippingSlowdown` (5s, 10s), `kafkaQueueProblems` (1s, 3s, 5s) | |
| Configuration error | none | recreate a service with a wrong address through our **own** compose override file (never edit the demo) |
| Bad deployment | `cartFailure`, `paymentFailure` (10-100%), `adFailure`, `productCatalogFailure`, `paymentUnreachable` | write the "deployment" into `changes.csv` with a new version string |

Other flags: `adHighCpu`, `adManualGc`, `emailMemoryLeak`, `kafkaConsumerDead`, `failedReadinessProbe`, `cartMetricCardinalityOverflow`, `emitRawPii`, `loadGeneratorFloodHomepage`, `webInteractionSlowdown`, `aiSlowResponse`, `aiRunawayAgent`. Do not use the AI ones.

---

## 9. How code controls the demo

### 9.1 Flags (Teja)
flagd-ui has a small API: `GET /api/read` returns `{"flags": {...}}`; `POST /api/write` takes `{"data": <the whole flag document>}` and replaces it **(read the code: `src/flagd-ui/lib/flagd_ui_web/controllers/feature_controller.ex`)**.
* Through Envoy the UI lives at `/feature/`. **Confirm which URL works** for the API: `http://localhost:8080/feature/api/read` or the random host port of flagd-ui (`docker compose port flagd-ui 4000`). Put the answer in `docs/flags_note.md` and in a setting.
* Procedure to switch a flag: read all flags, change one `defaultVariant`, write the whole document back, read again to **confirm**, wait a few seconds for flagd to reload.
* Undo = write the original `defaultVariant`. Always do it in `finally`.

### 9.2 Containers and network (Teja)
* Container names are fixed: `docker stop cart`, `docker start cart`, `docker restart cart`, `docker kill payment`.
* The Docker network is called `opentelemetry-demo`.
* Network delay without editing the demo: run a helper container in the target's network namespace, for example `docker run --rm --net container:cart --cap-add NET_ADMIN nicolaka/netshoot tc qdisc add dev eth0 root netem delay 200ms`, undo with `tc qdisc del dev eth0 root` **(standard technique; test on Windows/WSL 2 in Week 2)**. This needs internet to pull the helper image once.
* Wait until a restarted container is healthy before continuing (`docker inspect --format '{{.State.Status}}' cart`).

### 9.3 Python side
```
python -m app.faults.inject --fault service_crash --target cart --duration 60
```
Implemented as classes in `backend/app/faults/` (see `docs/contracts.md` section 3). The runner calls the same classes; no shell scripts.

---

## 10. Data integrity rules for the connection (short form)

Full text: `docs/team-prompt.md`, section "OpenTelemetry connection and data integrity".

1. **Before every run:** `python -m app.telemetry.doctor` exits 0 and `/api/v1/health/ready` is `ready`; no flag is on; no container is stopped.
2. **Timestamps:** UTC; the window is the `start` / `end` **returned by the fault script**.
3. **Always undo** the fault; if undo fails mark the run `failed` and tell the team.
4. **Export immediately** after the run (Jaeger forgets). **Zero rows = failed run.**
5. **A run enters the dataset only if** `RunFolder.is_complete()`.
6. **Never edit the demo**, never hand-edit run data, never delete failed runs (mark them).
7. **Same setup for every run:** same demo version, same load, same window lengths; write them in `meta.json` / `docs/setup.md`.

---

## 11. Plan to the end of Week 3, with dependencies

Today is Thu 10 Dec (end of Week 1). Weeks: 2 = Wed 16-Thu 17 Dec, 3 = Wed 23-Thu 24 Dec.

### 11.1 Before Week 2 (Fri 11 - Tue 15 Dec): everyone, at home
| Who | Do | Check |
|---|---|---|
| All | Install Docker Desktop (WSL 2), `.wslconfig`, `hello-world` test (section 3) | `docker run hello-world` works |
| All | Clone repo, extract demo into `env/opentelemetry-demo/` | `compose.yaml` exists there |
| Pavan | **Pre-pull** images and do the first start; run the doctor | `docker compose ps` all running |
| Teja, Manideep | Pre-pull images at home (they will need the demo on Wed) | pull finishes |

### 11.2 Week 2, Wednesday 16 Dec
| Who | Does | How | Output |
|---|---|---|---|
| **Pavan** | Demo running on his laptop; open shop, Jaeger, Grafana; record RAM/CPU | Section 5 steps 4-8 | doctor output saved |
| **Teja** | Fault catalogue draft | For each of the six types: 2-3 target services, expected symptoms, duration, how to confirm the fault really happened (use section 8 table) | `docs/fault_catalogue.md` draft |
| **Manideep** | Check that every listed signal exists; one PromQL query per metric | `docs/signals.md`; use section 7.1; **needs Pavan's demo running** | `docs/signals.md` complete |
| **Ananya** | Literature work | no demo dependency | literature table |

### 11.3 Week 2, Thursday 17 Dec
| Who | Does | How | Output |
|---|---|---|---|
| **Pavan** | Start on Manideep's laptop; write `docs/setup.md`; `docs/services.csv` | Start from `seed_data/services.json`; verify callers/callees from real Jaeger traces (a trace shows which service calls which); fix the seed file if something differs and update the tests | demo live on 2 laptops; setup guide; service list |
| **Teja** | Inject **two** faults by hand and watch symptoms; confirm the flag API URL; test the network-delay helper | Example: `docker stop cart`; flag `paymentFailure` at 50%; watch Jaeger error spans and Grafana | catalogue approved by guide; `docs/flags_note.md` |
| **Manideep** | Export one **normal 10-minute run** by hand: metrics CSV, traces JSON, logs | Use the queries from Wednesday; traces within the Jaeger limit; decide logs source (D2) with Pavan | files in `data/samples/` |
| **Ananya** | Literature table finished | | |

**Dependencies in Week 2:** Teja and Manideep both need Pavan's running demo and the doctor to pass. If the demo is unstable (memory), Pavan first raises `.wslconfig` to 12 GB; only if that is not enough he tells the team and uses the demo's lighter mode (core + observability, like `make start-minimal`). Kafka, accounting and fraud-detection will then be missing and the doctor will warn about them.

### 11.4 Week 3, Wednesday 23 Dec
| Who | Does | How | Needs from others |
|---|---|---|---|
| **Pavan** | Agree the run-folder layout (`docs/contracts.md` section 2); write the **runner skeleton** | `backend/app/runner/`: pre-flight (doctor + readiness), `RunFolder.create`, call fault, call exporters, write `meta.json`, update status | layout agreed with Teja and Manideep **first thing Wednesday** |
| **Teja** | Fault classes: service crash, DB/cache failure, network delay (inject + undo) | `FaultInjector` subclasses, register, test with `python -m app.faults.inject` | Pavan's running demo |
| **Manideep** | Turn exports into three exporter classes | `TelemetryExporter` subclasses with `export(start, end, out_dir)`, tests with fake HTTP | Pavan's layout |
| **Ananya** | Python environment; Top-1, Top-3, MRR functions | `backend/app/ml/` | none |

### 11.5 Week 3, Thursday 24 Dec (review day)
| Who | Does | Output at review |
|---|---|---|
| **Teja** | Fault classes: API timeout, configuration error, bad deployment; test all six once | all six work through one command |
| **Manideep** | Test exporters on Pavan's test runs; agree file names | exporters called by the runner |
| **Pavan** | Plug in one fault + the exporters; **three test runs** | runner completes one full run, folder saved |
| **Ananya** | Grouped split by run ID with tests | code with passing tests; SRS draft |

### 11.6 End-to-end rehearsal (Thursday morning, all four together, 30 minutes)
```
1. ./env/start-demo.sh                         # wait 5 min
2. cd backend && python -m app.telemetry.doctor   # exit 0
3. Runner: pre-flight -> normal window -> fault (e.g. service_crash on cart, 120 s) -> undo -> export
4. Check: runs/R0001/ has meta.json, changes.csv, label.json, metrics.csv, traces.json, logs/
5. Check: RunFolder('../runs', 'R0001').is_complete() is True
6. Open Jaeger and Grafana for the fault window: errors visible for the target service
7. Dashboard (http://localhost:5173) shows System health Up
```
If step 6 shows no symptom, the fault did not really happen: the run is **invalid**, fix the script first.

### 11.7 Dependency summary

| Provider | Gives | To | By |
|---|---|---|---|
| Pavan | Working demo + `docs/setup.md` | Everyone | Wed 16 Dec (demo), Thu 17 Dec (guide) |
| Pavan | Run-folder layout and runner skeleton | Teja, Manideep | Wed 23 Dec |
| Teja | Six fault classes | Pavan | Thu 24 Dec |
| Manideep | Three exporters | Pavan | Thu 24 Dec |
| Teja, Manideep | Fault window and exports for the sample runs | Pavan (runner) | Thu 24 Dec |
| Ananya | Metrics, grouped split | Teja, Manideep | Thu 24 Dec |

**If something slips:** Teja late -> Pavan tests the runner with a dummy fault class; Manideep late -> Pavan tests with an exporter that writes sample files; demo down -> stop and fix, nothing else moves.

---

## 12. Troubleshooting

| Symptom | Likely cause | Fix |
|---|---|---|
| Containers `restarting` / `exited (137)` | Out of memory | `.wslconfig` `memory=12GB`; close other apps; check `docker stats` |
| `port is already allocated` (8080 or 9090) | Another program uses it | Stop that program; do not edit the demo's `.env` |
| `docker compose` complains about `--env-file` | Old Docker Compose | Update Docker Desktop |
| Image pull fails / very slow | Network | Retry; pre-pull at home |
| Shop opens but Jaeger shows few services | Services still starting, or no traffic | Wait 5 minutes; check load generator state |
| Doctor: prometheus FAIL | Not started or port 9090 busy | `docker compose ... ps`; `docker logs prometheus` |
| Doctor: metrics per service WARN (missing X) | Service not running or not traced | `docker logs X`; compare with the catalogue |
| Doctor: traffic WARN | Load generator stopped or just started | Open `/loadgen/` and start it; wait 5 min |
| Doctor: flag api WARN | Path through Envoy differs | Teja finds the working URL (section 9.1) |
| Prometheus query returns empty | Range shorter than 2 samples (60 s data) | Use `[2m]` or longer |
| Traces missing for an old run | Jaeger memory limit or restart | Export right after each run |
| Backend in Docker cannot see the demo | `localhost` points to the container | Use `host.docker.internal` (already set in `docker-compose.yml`) |
| Windows script blocked | PowerShell execution policy | `Set-ExecutionPolicy -Scope Process Bypass` then run again |

---

## 13. Decisions to settle with the guide in Week 2

| # | Question | Options | Recommendation |
|---|---|---|---|
| D1 | Fault window length (application metrics have 60 s resolution) | 2 min / 5 min / 10 min | at least 5 minutes of fault plus a normal window of the same length; state it in `meta.json` |
| D2 | Logs source | OpenSearch / `docker logs` | OpenSearch for the dataset |
| D3 | Network delay method | helper container with `tc` / Toxiproxy | helper container (no demo edits) |
| D4 | Configuration-error fault | our own compose override file recreating one service | yes, kept under `env/` (not in the demo folder) |
| D5 | Warm-up and recovery times | fixed waits / wait until healthy | wait until healthy, with a maximum |

Write each decision in `docs/setup.md` with the date and the people who agreed.

---

## 14. Quick reference

```bash
# start / stop (repo root)
./env/start-demo.sh        .\env\start-demo.ps1
./env/stop-demo.sh         .\env\stop-demo.ps1

# check (backend/)
python -m app.telemetry.doctor [--json]

# Prometheus / Jaeger by hand
curl "http://localhost:9090/api/v1/label/__name__/values"
curl "http://localhost:9090/api/v1/query?query=sum(rate(traces_span_metrics_calls_total[2m]))"
curl "http://localhost:8080/jaeger/ui/api/services"

# flags (confirm URL first)
curl "http://localhost:8080/feature/api/read"

# containers
docker stats --no-stream
docker logs --since 10m checkout
docker stop cart && docker start cart
```

Settings (environment variables or `backend/.env`): `RCA_DEMO_BASE_URL`, `RCA_PROMETHEUS_URL`, `RCA_JAEGER_URL`, `RCA_OPENSEARCH_URL`.
