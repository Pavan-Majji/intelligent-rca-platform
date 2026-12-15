# Failure Flags Mapping (`flagd` → 6 Fault Types)

**Owner:** Kethavathu Teja Durga Naik (`238T1A0581`)  
**Status:** Week 1 deliverable

This document maps the OpenTelemetry Demo's built-in `flagd` failure flags (`src/flagd/demo.flagd.json`, 22 flags total) to our **6 planned fault categories**.

---

## 1. Mapping to Our 6 Fault Types

| # | Fault Type | Built-in `flagd` Flags (If Applicable) | External Injection Method (Required / Supplement) |
|---|---|---|---|
| 1 | **`service_crash`** | `failedReadinessProbe` (cart readiness failure) | `docker stop` / `docker kill` on target microservice container; undo with `docker start` |
| 2 | **`database_failure`** | `valkeyMemoryPressure` (Valkey OOM), `productCatalogLockContention` (Postgres lock), `recommendationCacheFailure` | `docker stop astronomy-db` or `docker stop valkey-cart`; undo with `docker start` |
| 3 | **`api_timeout`** | `paymentUnreachable`, `intlShippingSlowdown`, `imageSlowLoad` | `flagd` flag toggle or artificial endpoint timeout; undo by turning flag `off` |
| 4 | **`network_delay`** | *(None — `flagd` does not inject packet-level network latency)* | `tc netem` inside container or Toxiproxy sidecar; undo by removing delay rule |
| 5 | **`configuration_error`** | *(None — `flagd` flags are not env-var misconfigs)* | Restart target service with an invalid environment variable (wrong host/port); undo by restarting with original env |
| 6 | **`bad_deployment`** | `paymentFailure`, `cartFailure`, `productCatalogFailure`, `adFailure`, `kafkaConsumerDead`, `kafkaQueueProblems` | Deploy faulty service version / enable failure flag at startup and log new version in `changes.csv`; undo by rolling back |

---

## 2. Flags Excluded from Our 6 Fault Types
The following `flagd` flags exist in the demo but are **not** part of our 6 fault categories:
- `aiRunawayAgent`, `aiSlowResponse` (AI agent stack not used in our baseline)
- `emitRawPii` (telemetry redaction demo, not a failure)
- `loadGeneratorFloodHomepage`, `webInteractionSlowdown` (traffic/browser load, not service faults)
- `adHighCpu`, `adManualGc`, `emailMemoryLeak`, `cartMetricCardinalityOverflow` (resource/SDK demos)

---

## 3. Common CLI Contract (Week 3)
All 6 fault scripts will be invoked through one unified CLI:
```bash
python -m app.faults.inject --fault <type> --target <service> --duration <seconds>
```
Each script must automatically undo the fault at the end of `<duration>` and output exact UTC `start` and `end` timestamps as JSON.
