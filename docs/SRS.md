\# Software Requirements Specification (SRS)

\## Intelligent Root Cause Analysis (RCA) Platform



\*\*Version:\*\* 1.0 (Week 3 Draft)  

\*\*Date:\*\* December 2026  

\*\*Team:\*\* Batch B-12 (Pavan, Teja, Manideep, Ananya)



\---



\## 1. Purpose \& Scope

The Intelligent RCA Platform localizes the root-cause microservice for software failures using multi-modal telemetry (\*\*Metrics, Logs, Traces, and Software-Change Events\*\*) collected from the \*\*OpenTelemetry (OTel) Demo\*\* environment. Root-cause localization is formulated as a per-run ranking problem evaluated with \*\*Top-1\*\*, \*\*Top-3\*\*, and \*\*Mean Reciprocal Rank (MRR)\*\* using `run\_id`-grouped validation to prevent data leakage.



\---



\## 2. Functional Requirements

\- \*\*FR1 — Fault Injection (`backend/app/faults/`):\*\* Support 6 fault categories (`service\_crash`, `database\_failure`, `api\_timeout`, `network\_delay`, `configuration\_error`, `bad\_deployment`) via a unified CLI with automatic undo/recovery and UTC `{start, end}` JSON timestamps.

\- \*\*FR2 — Telemetry Exporters (`backend/app/telemetry/`):\*\* Expose `run\_exporters()` to collect metrics, traces, and logs for the full experiment window.

\- \*\*FR3 — Automated Experiment Runner (`backend/app/runner/`):\*\* Verify OTel Demo health, record a normal baseline window, trigger fault injection, wait for recovery, export telemetry, and persist run artifacts under `runs/<run\_id>/` (`meta.json`, `changes.csv`, `metrics.csv`, `traces.json`, `logs/`) and `run\_log.csv`.

\- \*\*FR4 — ML Evaluation \& Splitting (`backend/app/ml/`):\*\* Provide `compute\_ranking\_metrics` (`Top-1`, `Top-3`, `MRR` excluding normal runs with no faults) and `run\_id`-grouped splitting (`GroupShuffleSplit` and 5-fold `GroupKFold`) to ensure zero run overlap between train and test sets.



\---



\## 3. Non-Functional Requirements

\- \*\*NFR1 — Reproducibility:\*\* Fixed random seeds for dataset splitting and versioned experiment artifacts per `run\_id`.

\- \*\*NFR2 — Reliability \& Safety:\*\* All fault-injection scripts must automatically roll back injected faults even if errors occur during execution.

\- \*\*NFR3 — Data Integrity:\*\* Grouped splitting must strictly prevent data leakage across services belonging to the same `run\_id`.

\- \*\*NFR4 — Maintainability:\*\* Modular directory structure (`backend/app/faults/`, `telemetry/`, `runner/`, `ml/`) backed by `pytest` unit tests.



\---



\## 4. Hardware \& Software Requirements

\### Software

\- \*\*OS:\*\* Windows (with Git Bash / UCRT64)

\- \*\*Language \& Runtime:\*\* Python 3.14.11 with `.venv` virtual environment

\- \*\*Core Libraries:\*\* `numpy`, `pandas`, `scikit-learn`, `pytest`

\- \*\*Target System:\*\* OpenTelemetry (OTel) Demo microservices environment

\- \*\*Version Control:\*\* Git \& GitHub



\### Hardware (Minimum Recommended)

\- \*\*CPU:\*\* Quad-core processor (x64)

\- \*\*RAM:\*\* 8 GB minimum (16 GB recommended for running OTel Demo containers)

\- \*\*Storage:\*\* 20 GB free disk space for telemetry logs, traces, and experiment artifacts

