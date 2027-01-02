# Weekly log

**Batch:** B-12 — Intelligent Root Cause Analysis Platform  
**Repository:** `https://github.com/Pavan-Majji/intelligent-rca-platform`  
**Full Commit History:** https://github.com/Pavan-Majji/intelligent-rca-platform/commits/main

Add one row after each Thursday review.

---

## Summary Table (Weeks 1–4)

| Week | Dates | Done | Not done / carried over | Guide feedback | Signed off |
|---|---|---|---|---|---|
| 1 | 9–10 Dec 2026 | Repo setup (`FastAPI`, `React/Vite`, CI/CD, `contracts.md`), ML problem formulation (`problem_formulation.md`), telemetry signals spec (`signals.md`), 22 `flagd` flags mapped to 6 fault types (`flags_note.md`). | Live OTel Demo baseline & exporters. | — | Yes |
| 2 | 16–17 Dec 2026 | OTel Demo running in lightweight mode (15 candidate services, `services.csv`), 8-paper literature review (`literature_review.md`), 6-category fault catalogue (`fault_catalogue.md`), normal baseline export (`712` metrics, `2,976` traces, `7,785` logs). | Fault injectors & `ExperimentRunner`. | — | Yes |
| 3 | 23–24 Dec 2026 | `ExperimentRunner` CLI (`300s` baseline + `300s` fault + auto-undo + UTC export), all 6 fault injector classes, Prometheus/Jaeger v3/Docker logs exporters, `Top-1`/`Top-3`/`MRR` + 5-fold `GroupKFold` split (`SRS.md`). | Pilot runs & `changes.csv` decoy integration. | — | Yes |
| 4 | 30–31 Dec 2026 | Leakage-safe `ChangeLogger` & decoy helper, `run_loader.py` & `audit_runs.py` (`142/142` backend tests passing), `XGBRanker` + Use Case diagram (`PR #25`), and Review 1 PPT & UML diagrams. | Full 240-run campaign execution. | — | Yes |
| 5 | 31 Dec 2026 | **Full 240-run fault-injection campaign (`R0001`–`R0240`, all `240` runs `ok` in `runs/run_log.csv`)**, `run_campaign.ps1` fix, cleanup of pre-fix archives/caches, docs sync, and `main` push (`5185dd3`). | Feature matrix (`dataset_v1.csv`), ML training (`RF`, `XGBoost`, `XGBRanker`) & SHAP integration. | — | Yes |

---

## Detailed Member-Wise Log

### Week 1 (Wed 9 – Thu 10 Dec 2026 | Phase 0: Kick-off & Corrections)

| Member | Tasks Completed | Exact Files | Commit Date & Hash | Status | Remarks |
|---|---|---|---|---|---|
| **Pavan (Team Lead)** | Created GitHub repository (`Pavan-Majji/intelligent-rca-platform`), set up production-grade FastAPI backend, React (Vite) frontend, CI/CD, `.gitignore`, `README.md`, `CONTRIBUTING.md`, `docs/contracts.md`, and OpenTelemetry Demo setup scripts. | `README.md`, `CONTRIBUTING.md`, `docs/contracts.md`, `backend/`, `frontend/`, `env/` | **10 Dec 2026** [`ed644a9`](https://github.com/Pavan-Majji/intelligent-rca-platform/commit/ed644a9) | ✅ Done | Repo live & team added |
| **Ananya** | Formulated the ML problem statement (5 core points: `(run_id, candidate_service)`, binary labels, ranking, `GroupKFold`, Top-1/Top-3/MRR). | `docs/problem_formulation.md` | **15 Dec 2026** [`062f6af`](https://github.com/Pavan-Majji/intelligent-rca-platform/commit/062f6af) | ✅ Done | Clear & approved |
| **Manideep** | Documented all telemetry signals (Prometheus metrics, Jaeger traces, logs, dependencies, change events) and ground rules. | `docs/signals.md` | **15 Dec 2026** [`3aef074`](https://github.com/Pavan-Majji/intelligent-rca-platform/commit/3aef074) | ✅ Done | Matches 15 running services |
| **Teja** | Mapped OpenTelemetry Demo's 22 `flagd` failure flags to our 6 fault categories and defined the Week 3 CLI contract. | `docs/flags_note.md` | **15 Dec 2026** [`68d69d6`](https://github.com/Pavan-Majji/intelligent-rca-platform/commit/68d69d6) | ✅ Done | Complete mapping |

---

### Week 2 (Wed 16 – Thu 17 Dec 2026 | Phase 1: Setup & Literature)

| Member | Tasks Completed | Exact Files | Commit Date & Hash | Status | Remarks |
|---|---|---|---|---|---|
| **Pavan (Team Lead)** | Ran OpenTelemetry Demo cleanly (lightweight mode without Kafka/OpenSearch), documented setup & troubleshooting, and verified 15 running candidate services + dependency graph. | `docs/setup.md`, `docs/services.csv` | **15 Dec 2026** [`e3cefce`](https://github.com/Pavan-Majji/intelligent-rca-platform/commit/e3cefce) *(Updated 22 Dec: `18→15`)* | ✅ Done | Clean baseline verified |
| **Ananya** | Completed 8+ paper literature review table (MHP-RCA, Eadro, Nezha, MULAN, CloudRCA, DiagFusion, RCAEval, MicroRCA) and refined the software-change novelty statement. | `docs/literature_review.md` | **16 Dec 2026** [`205bf7f`](https://github.com/Pavan-Majji/intelligent-rca-platform/commit/205bf7f) | ✅ Done | Strong novelty angle |
| **Teja** | Defined the 6-category Fault Catalogue (targets, injection methods, `300s` duration, auto-undo, verification checks, decoy policy). | `docs/fault_catalogue.md` | **17 Dec 2026** [`571655d`](https://github.com/Pavan-Majji/intelligent-rca-platform/commit/571655d) | ✅ Done | All 6 faults covered |
| **Manideep** | Verified Prometheus & Jaeger v3 endpoints and exported a clean 10-minute normal baseline sample (`712` metrics, `2,976` traces, `7,785` logs). | `data/samples/normal_20261216T195244Z/` | **17 Dec 2026** *(Merged in [`ef8df66`](https://github.com/Pavan-Majji/intelligent-rca-platform/commit/ef8df66))* | ✅ Done | Jaeger v3 verified |

---

### Week 3 (Wed 23 – Thu 24 Dec 2026 | Phase 2: Fault Injection Pipeline)

| Member | Tasks Completed | Exact Files | Commit Date & Hash | Status | Remarks |
|---|---|---|---|---|---|
| **Pavan (Team Lead)** | Built the `ExperimentRunner` class & CLI (baseline window → fault injection → recovery → telemetry export → `meta.json` & `runs/run_log.csv`) with unit tests (`2/2` passed). | `backend/app/runner/experiment_runner.py`, `backend/tests/test_runner.py` | **19 Dec 2026** [`68790aa`](https://github.com/Pavan-Majji/intelligent-rca-platform/commit/68790aa) | ✅ Done | End-to-end tested |
| **Teja** | Implemented all 6 fault-injection classes + shared Docker helper and unit tests. | `backend/app/faults/*.py`, `backend/tests/test_faults.py` | **18 Dec 2026** [`8d26ffb`](https://github.com/Pavan-Majji/intelligent-rca-platform/commit/8d26ffb) | ✅ Done | `api_timeout` & `network_delay` revised |
| **Manideep** | Implemented Prometheus, Jaeger v3, and OpenSearch/`docker logs` exporters, factory, and `sample_export.py` with unit tests (`34/34` passed). | `backend/app/telemetry/*.py`, `backend/tests/test_exporters.py` | **19 Dec 2026** [`ef8df66`](https://github.com/Pavan-Majji/intelligent-rca-platform/commit/ef8df66) | ✅ Done | CI green |
| **Ananya** | Implemented `Top-1`, `Top-3`, `MRR` metric functions + 5-fold `GroupKFold` split, and completed SRS draft (`PR #21`). | `backend/app/ml/metrics.py`, `backend/app/ml/split.py`, `docs/SRS.md`, `tests/test_metrics_and_split.py` | **19 Dec 2026** [`83d9743`](https://github.com/Pavan-Majji/intelligent-rca-platform/commit/83d9743) | ✅ Done | Move test to `backend/tests/` later |

---

### Week 4 (Wed 30 – Thu 31 Dec 2026 | Phase 2: Full Campaign, Pilot Runs & Diagrams)

| Member | Tasks Completed | Exact Files | Commit Date & Hash | Status | Remarks |
|---|---|---|---|---|---|
| **Teja** | Implemented `changes.csv` logger and decoy-change helper (leakage-safe separation) + unit tests (`PR #20`). | `backend/app/faults/changes.py`, `backend/app/faults/__init__.py`, `backend/tests/test_changes.py` | **19 Dec 2026** [`e44930a`](https://github.com/Pavan-Majji/intelligent-rca-platform/commit/e44930a) | ✅ Done | Zero leakage verified |
| **Pavan (Team Lead)** | Completed 20 pilot runs (`R0001`–`R0020`), wired `ChangeLogger` + `label.json` into `ExperimentRunner`, and finalized Review 1 PPT & System Architecture diagram. | `runs/`, `runs/run_log.csv`, `backend/app/runner/experiment_runner.py` | **20 Dec 2026** [`652b5ad`](https://github.com/Pavan-Majji/intelligent-rca-platform/commit/652b5ad) | ✅ Done | Pilot runs & wiring complete; System Architecture diagram drawn (upload/push to GitHub pending) |
| **Manideep** | Built `run_loader.py`, `audit_runs.py`, and fixed Jaeger v3 trace span loss with unit tests (`PR #22`). | `backend/app/telemetry/run_loader.py`, `audit_runs.py`, `traces_exporter.py`, `backend/tests/test_run_loader.py`, `test_audit_runs.py` | **20 Dec 2026** [`6bf9c0f`](https://github.com/Pavan-Majji/intelligent-rca-platform/commit/6bf9c0f) | ✅ Done | `142/142` backend tests pass |
| **Ananya** | Implemented `XGBRanker` (`ranker.py`), evaluation results table (`report.py`), unit tests, and finalized Use Case diagram (`PR #25`). | `backend/app/ml/ranker.py`, `backend/app/ml/report.py`, `tests/test_xgbranker_and_table.py`, `docs/diagrams/use_case_diagram.png` | **26 Dec 2026** [`22f6dee`](https://github.com/Pavan-Majji/intelligent-rca-platform/commit/22f6dee) | ✅ Done | `XGBRanker` complete; Use Case diagram drawn (upload/push to GitHub pending) |

---

### Week 5 (Thu 31 Dec 2026 | Phase 2–3: Full 240-Run Campaign & Handover)

| Member | Tasks Completed | Exact Files | Commit Date & Hash | Status | Remarks |
|---|---|---|---|---|---|
| **Pavan (Team Lead)** | Fixed `run_campaign.ps1` skip logic (only skip if `status=ok` in `run_log.csv`), completed **full 240-run campaign (`R0001`–`R0240`, all 240 `ok`, 0 missing)**, cleaned old pre-fix archive folders and caches, synced `docs/*.md`, verified `142/142` `pytest`, and pushed to `main`. | `backend/run_campaign.ps1`, `docs/*.md`, `data/samples/` | **31 Dec 2026** [`5185dd3`](https://github.com/Pavan-Majji/intelligent-rca-platform/commit/5185dd3) | ✅ Done | Campaign 100% complete; ready for `dataset_v1.csv` & ML training |
| **Teja** | Differentiated `api_timeout`, `network_delay`, `bad_deployment`, aligned decoys, and used privileged `tc qdisc replace` in `network_delay`; all 6 fault injectors ran cleanly across all 240 campaign runs. | `backend/app/faults/api_timeout.py`, `backend/app/faults/network_delay.py`, `backend/tests/test_faults.py` | **23 Dec 2026** [`e46229d`](https://github.com/Pavan-Majji/intelligent-rca-platform/commit/e46229d), [`2745f46`](https://github.com/Pavan-Majji/intelligent-rca-platform/commit/2745f46) | ✅ Done | Zero fault-injection failures across 240 runs |
| **Manideep** | Audited all 240 runs and built the Week 5 feature matrix. | [Builder](../backend/app/telemetry/build_features.py), [audit](week5_telemetry_audit.md), [schema](dataset_v1_columns.json), [tests](../backend/tests/test_build_features.py) | **2 Jan 2027** [`8f009f0`](https://github.com/Pavan-Majji/intelligent-rca-platform/commit/8f009f072a74bc948630aec07f4bb3fcf5e88458) | ✅ Done | 3,600 rows, 59 features, one positive per run. No decoy changes observed. Dataset excluded from Git. (`146/146` tests pass) |
| **Ananya** | Ran 5-fold `GroupKFold` training & evaluation (`RF`, `XGBoost`, `XGBRanker`), ablation study, and SHAP `TreeExplainer` summary on `dataset_v1.csv` (`PR #38`). | `backend/app/ml/run_week5.py`, `docs/week5_ml_results.md` | **2 Jan 2027** [`5a63e16`](https://github.com/Pavan-Majji/intelligent-rca-platform/commit/5a63e16) | ✅ Done | Week 5 ML & SHAP complete (`146/146` tests pass) |

---

## Overall Verification Snapshot
- **Campaign Runs (`runs/run_log.csv`):** `240` unique `ok` runs (`R0001`–`R0240`), `0` missing.
- **Backend CI (`ruff` & `pytest`):** All lint/format checks passed, `146/146` backend tests passed.
- **Cleanup Completed (31 Dec 2026):** Removed `runs_archive_pre_fix_*`, `.pytest_cache`, `.ruff_cache`, `__pycache__`, and `AGENTS.md`.
