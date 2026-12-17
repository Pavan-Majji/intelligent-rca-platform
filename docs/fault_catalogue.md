# Fault Catalogue (6 Fault Categories)

This catalogue defines the **6 controlled fault categories** used in our experiments, their target services, injection methods, durations, automatic recovery steps, and verification checks.

---

## 1. Fault Catalogue Table

| # | Fault Type | Target Services (From `services.csv`) | Injection Method | Default Duration | Automatic Undo / Recovery | Verification Check |
|---|---|---|---|---|---|---|
| 1 | **`service_crash`** | `cart`, `payment`, `shipping`, `recommendation` | `docker stop <service>` (or `flagd`: `failedReadinessProbe` for `cart`) | `300s` (5 min) | `docker start <service>` and wait until healthy | `docker inspect --format '{{.State.Running}}' <service>` returns `false`; error rate spikes in callers |
| 2 | **`database_failure`** | `valkey-cart`, `astronomy-db` | `docker stop <db>` or `flagd` (`valkeyMemoryPressure`, `productCatalogLockContention`) | `300s` (5 min) | `docker start <db>` / turn `flagd` flag `off` | `cart` or `product-catalog` logs show DB connection/OOM errors; error rate > 0 |
| 3 | **`api_timeout`** | `payment`, `shipping`, `image-provider` | `flagd` (`paymentUnreachable`, `intlShippingSlowdown`, `imageSlowLoad`) | `300s` (5 min) | Turn `flagd` flag `off` | p95 latency spikes in Prometheus / Jaeger spans show timeout errors |
| 4 | **`network_delay`** | `checkout`, `cart`, `product-catalog`, `payment` | `tc netem` inside container or Toxiproxy sidecar (e.g., +500ms delay) | `300s` (5 min) | Remove `tc netem` rule / Toxiproxy toxic | p95 span duration increases by ~500ms in Jaeger & Prometheus |
| 5 | **`configuration_error`** | `checkout`, `cart`, `recommendation`, `shipping` | Restart target container with an invalid env var (wrong host/port) | `300s` (5 min) | Restart container with original env var | Target service logs show connection/config error; callers fail |
| 6 | **`bad_deployment`** | `payment`, `cart`, `product-catalog`, `ad` | Enable failure flag at startup (`paymentFailure`, `cartFailure`, `productCatalogFailure`, `adFailure`) + log new version in `changes.csv` | `300s` (5 min) | Roll back to previous version / disable flag | `changes.csv` records deployment; target service error rate spikes |

---

## 2. Decoy Changes Policy
- In **~1/3 of all runs** (including some normal runs), a harmless change (container restart or minor version bump with no fault) is injected on a random non-root-cause service and logged in `changes.csv`.
- **Leakage Rule:** `changes.csv` never contains the word `decoy` or `is_cause`. The decoy flag is stored **only** in `label.json` / `LABELS`.

---

## 3. Unified CLI Contract (Week 3)
```bash
python -m app.faults.inject --fault <type> --target <service> --duration 300
```
Outputs exact UTC `start` and `end` timestamps as JSON and guarantees automatic recovery even on error.

