# OpenTelemetry Demo Setup Guide

**Target Environment:** Windows 11 + Docker Desktop (WSL2) + OpenTelemetry Demo v3.1.0

---

## 1. Prerequisites
1. **Docker Desktop (WSL2 backend)** installed and running.
2. **Git** and **Python 3.11+** installed.
3. **Node.js 20+** (for the React frontend).
4. **RAM Configuration (`.wslconfig`):**
   - The full OpenTelemetry Demo uses ~8.3 GB RAM. On a 16 GB laptop, WSL2 defaults to 50% (8 GB), which can cause OOM/timeouts.
   - Create/edit `C:\Users\<your-username>\.wslconfig`:
     ```ini
     [wsl2]
     memory=12GB
     ```
   - Restart WSL (`wsl --shutdown`) and reopen Docker Desktop.

---

## 2. Starting the OpenTelemetry Demo

Place the OpenTelemetry Demo in `env/opentelemetry-demo/` (ignored by `.gitignore`).

### Full Stack (Recommended — includes Kafka, Accounting, Fraud Detection)
```powershell
docker compose -f compose.yaml -f compose.full.yaml -f compose.observability.yaml up --detach
```

### Light Stack (If RAM is tight — skips Kafka, Accounting, Fraud Detection)
```powershell
docker compose -f compose.yaml -f compose.observability.yaml up --detach
```

### Stop Everything
```powershell
docker compose -f compose.yaml -f compose.full.yaml -f compose.observability.yaml down
```

---

## 3. Verifying the Baseline

| Service | URL | Expected State |
|---|---|---|
| **Astronomy Shop (UI)** | `http://localhost:8080` | Products load cleanly |
| **Jaeger UI (Traces)** | `http://localhost:8080/jaeger/ui` | 14+ services, traces flowing |
| **Prometheus (Metrics)** | `http://localhost:9090` | Metrics scraping active |
| **Grafana (Dashboards)** | `http://localhost:8080/grafana/` | Dashboards load |
| **Feature Flags (`flagd`)** | `http://localhost:8080/feature/` | All 22 flags **off** before tests |
| **Load Generator (Locust)** | `docker compose port load-generator 8089` | Only `/prompt` fails (AI agent not started); shop APIs **0% failures** |

### Backend Telemetry Check
From `backend/` (inside your Python virtual environment):
```powershell
python -m app.telemetry.doctor
```

---

## 4. Common Issues & Fixes Observed
1. **`unexpected EOF` while pulling images:** Re-run `docker compose ... up --detach`; Docker resumes from cached layers.
2. **`kafka` or `opensearch` unhealthy on first boot:** Re-run `docker compose ... up --detach` once images are pulled.
3. **Grafana `x509: certificate signed by unknown authority`:** Corporate/college SSL proxy blocks online plugin download. Comment out `GF_INSTALL_PLUGINS` in `compose.observability.yaml` and recreate `grafana`.
4. **Products not showing in Astronomy Shop:** Run `docker compose restart product-catalog checkout` and wait ~60s.
5. **Locust `/loadgen/` returns `upstream connect error`:** Use the direct mapped host port from `docker compose port load-generator 8089`.

---

## 5. Post-Campaign Workflow (After `R0001`–`R0240` Complete)
Once all 240 runs are exported to `runs/`:
- **OTel Demo Docker is no longer required** for feature building, ML training, or dashboard serving (you can stop OTel Demo containers to free RAM).
- **PostgreSQL** (local or Docker) is required for storing/serving runs, predictions, and SHAP evidence via FastAPI (`:8000`) and React/Vite (`:5173`).
