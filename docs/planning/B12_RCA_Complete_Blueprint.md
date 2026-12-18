---
title: "Intelligent Root Cause Analysis for Software Failures"
subtitle: "Batch B-12 | B.Tech Major Project 2026-27 | Complete Project Blueprint and Week-wise Working Guide"
---

**Guide:** Mr. R. Phani Kishore, Assistant Professor, Dept. of CSE
**Team:** Majji Pavan (Team Lead, 238T1A0596), Kethavathu Teja Durga Naik (238T1A0581), Muppalla Manideep Sai (238T1A05A0), Nidumolu Ananya (238T1A05C2)
**Schedule:** Every Wednesday and Thursday from 9 Dec 2026. Final review: Sat 20 Feb 2027.

> **How this document was built.** It combines: the abstract, the guide's instructions mail, the B-12 Master Plan, all four individual Work Plans, the Tenglish explanation, the MHP-RCA base paper, and the project idea and feature list given by Pavan. Where the stack differs from the original Work Plans (FastAPI instead of Flask, React frontend), the team's decision is used and marked **[Stack change - confirm with guide]**.

# 1. Project at a Glance

| Item | Detail |
|---|---|
| Title | Intelligent Root Cause Analysis for Software Failures |
| Domain | AIOps, Root Cause Analysis, Microservices, Machine Learning |
| Core idea | Learn from controlled fault experiments to rank which service is the real root cause, and explain why |
| Base paper | MHP-RCA (Information and Software Technology, vol. 189, 2026, article 107938) |
| Main models | Random Forest, XGBoost Classifier, XGBRanker |
| Explainability | SHAP |
| Main research question | Does software-change evidence improve root-cause ranking? |
| Evaluation | Top-1, Top-3, MRR, ablation, multi-dimensional evaluation |
| Backend | Python + FastAPI + Uvicorn |
| Database | PostgreSQL (or MySQL / SQLite if guide agrees) |
| Frontend | React (Vite) |
| Cost | All tools are free and open source |

# 2. Problem Statement

## 2.1 The problem in simple words

- Modern applications are made of many small connected services (frontend, cart, payment, order, database and so on).
- When one service fails, the services connected to it also show errors and delays.
- Example: the Payment service loses its database connection. Then payments fail, orders fail, cart becomes slow, and frontend errors rise.
- Many services look abnormal, but only one is the real root cause.
- Developers waste a lot of time checking the wrong services.

## 2.2 Formal problem statement

How can we automatically identify, rank and explain the service responsible for a failure in a microservice application, when many connected services show abnormal behaviour at the same time?

## 2.3 Why it is hard

- Failures spread along service dependencies (symptoms spread, causes do not).
- Evidence is spread across metrics, logs, traces and recent changes.
- A recent deployment or restart may or may not be the cause (decoy problem).
- Even the base paper reports low Top-1 accuracy (average AC@1 is 27.9%), so the task is genuinely difficult.

# 3. Proposed Solution

## 3.1 Solution in one paragraph

Build a controlled microservice environment (OpenTelemetry Demo on Docker). Inject six known types of failures automatically, many times. For every run, collect metrics, logs, traces, service dependencies and software change events. Convert this into a labelled dataset with one row per (run, candidate service). Train Random Forest, XGBoost and XGBRanker to score each service. Rank services, show the Top 3, explain each with SHAP, and show everything in a React dashboard backed by FastAPI and a database.

## 3.2 What the system gives as output

1. A ranked list of candidate root-cause services for each incident.
2. Top-3 services with scores.
3. Supporting evidence in plain words (for example "p95 latency rose 8x").
4. SHAP explanation (top 5 features per ranked service).
5. A "Reveal true cause" button for demonstration and evaluation.
6. Stored experiment history.

## 3.3 What makes it different (the research angle)

The most defensible novelty statement (from Ananya's plan):

> Investigating whether software-change evidence improves root-cause ranking in microservice systems, measured by ablation on a reproducible fault-injected dataset.

Do **not** claim "first to combine metrics, logs and traces". Eadro and Nezha already combine several sources.

# 4. Base Paper: MHP-RCA

## 4.1 What it does

MHP-RCA finds root causes using **causal analysis, without training labels**.

## 4.2 Pipeline

1. Collect metrics (Prometheus, Node Exporter) and audit logs (AuditBeat, auditd).
2. Detect anomalies: BIRCH clustering for metrics, DeepLog for audit logs.
3. Align the two kinds of events on one time axis (indicator function).
4. Build a causal graph with the Multivariate Hawkes Process and Granger causality (EM optimisation, BIC score with sparsity penalty).
5. Rank root causes with Personalized PageRank on the causal graph.

## 4.3 Experimental setup in the paper

- Four benchmarks: Bookinfo (4 services), Online-Boutique (11), Sock-Shop (7 business + 4 database), Train-Ticket (42).
- 120 injected faults in total.
- Five anomaly types: continuous pod restarting, abnormal pod scaling, latency delay, CPU hog, memory leak (injected using Chaos Mesh and Istio).
- Metrics: AC@1, AC@3, AC@5, AC@10, Avg@3, Avg@5, Avg@10.
- Average AC@1 is 27.9% with improvements of about 2.5% in AC@1 and 3.7% in AC@5 over the best baseline.

## 4.4 What the paper itself admits (our opportunities)

- It did **not** collect traces (only metrics and audit logs) because tracing needs code instrumentation.
- Asynchronous communication (for example RabbitMQ in Sock-Shop) breaks timestamp order and hurts causal inference.
- For CPU hog, audit logs even reduced accuracy.
- Efficiency degrades as the system grows.
- Evaluation covers mainly resource, process and network issues, not configuration errors or bad deployments.
- Multimodal learning methods raise feature dimension and cost.

# 5. Comparison: Base Paper vs Our Project

| Area | MHP-RCA (base paper) | Our proposed solution |
|---|---|---|
| Approach | Causal inference (unsupervised, no training labels) | Supervised learning-to-rank |
| Input data | Metrics + audit logs | Metrics + logs + traces + dependencies + change events |
| Anomaly detection | BIRCH + DeepLog | Features from fault window vs normal window, learned by models |
| Relationship modelling | Hawkes process + Granger causality | Dependency features (d_) and tree-based models |
| Ranking | Personalized PageRank | Random Forest, XGBoost, XGBRanker |
| Explainability | Causal graph | SHAP (top 5 features per ranked service) |
| Fault types | Pod restart, scaling, latency, CPU hog, memory leak | Service crash, DB/cache failure, API timeout, network delay, configuration error, bad deployment |
| Dataset | Four existing benchmarks | Own labelled, reproducible dataset (240+ runs) |
| Experiment execution | Not automated as a product | Fully automated runner with run log |
| Software changes | Not an explicit evidence type | Explicit change events plus decoy changes |
| Evaluation | AC@k, Avg@k | Top-1, Top-3, MRR, ablation, multi-dimensional evaluation |
| User interface | Ranked event list | Dashboard with evidence, SHAP and ground-truth reveal |

## 5.1 Honest comparison rules (important for viva)

1. The approved plan has only **two simple baselines** (anomaly-score and dependency-graph). These are **not** MHP-RCA.
2. A direct claim like "better than MHP-RCA" is valid only if MHP-RCA is reproduced on our data (its code is open source at github.com/WHU-AISE/MHP-RCA). This is optional and must be agreed with the guide.
3. Do not compare our numbers directly with the paper's numbers. The datasets and applications are different.
4. Without reproducing it, say: "We compare against two baselines and discuss conceptual differences from MHP-RCA."
5. Do not claim reduced diagnosis time unless you measure it.
6. State clearly that results are for the controlled OpenTelemetry Demo environment.

# 6. Proposed Features (all 15)

| No. | Feature | What it means |
|---|---|---|
| 1 | Microservice environment | Run a multi-service application using Docker |
| 2 | Multi-source data collection | Metrics, logs, traces, service dependencies |
| 3 | Software change tracking | Deployments, configuration changes, restarts |
| 4 | Automated fault injection | Six failure types with automatic undo |
| 5 | Decoy change detection | Harmless changes to test false blame |
| 6 | Automated experiment runner | Inject, collect, recover, save, log |
| 7 | Ground-truth generation | Record the real injected service for each run |
| 8 | Dataset and feature engineering | One row per (run, candidate service) |
| 9 | ML root-cause identification | Random Forest, XGBoost, XGBRanker |
| 10 | Root-cause ranking | Top-3 most likely services |
| 11 | SHAP explainability | Why this service was chosen |
| 12 | Performance evaluation | Top-1, Top-3, MRR |
| 13 | Evidence-source ablation | Test each evidence group's contribution |
| 14 | RCA dashboard | Incidents, ranking, evidence, explanation |
| 15 | Experiment history and database | Store runs, predictions, labels, results |

## 6.1 Feature details

### Feature 1: Microservice environment
- Tools: OpenTelemetry Demo, Docker, Docker Compose.
- Do: start all services, generate traffic with the demo's load generator, confirm all are healthy, document services and who calls whom (docs/services.csv).
- Output: a running application ready for experiments.

### Feature 2: Multi-source data collection
| Source | What is collected | Tool |
|---|---|---|
| Metrics | request rate, error rate, latency p50/p95/p99, CPU, memory, restarts | Prometheus (query_range API) |
| Logs | error and warning counts, new error messages, restart messages | Docker logs or the demo's log pipeline |
| Traces | spans, durations, failed calls, error spans | Jaeger HTTP API |
| Dependencies | callers and callees of each service | services.csv and trace-derived graph |

### Feature 3: Software change tracking
- Every configuration change or deployment (cause or not) writes one line into changes.csv: time, service, change type, old version, new version.
- The file must **never** contain the words "decoy" or "is the cause".

### Feature 4: Automated fault injection
One common command for all scripts:

```
python faults/inject.py --fault <type> --target <service> --duration <seconds>
```

| Fault | Injection method | Undo |
|---|---|---|
| Service crash | Stop or kill the container | Start it again |
| Database/cache failure | Stop the DB or cache container a service depends on | Start it again |
| API timeout | Built-in failure flag (flagd) or very large delay on one service port | Turn flag off or remove delay |
| Network delay | tc netem inside the container, or Toxiproxy | Remove delay rule |
| Configuration error | Restart a service with a wrong environment variable (wrong address or port) | Restart with correct value |
| Bad deployment | Deploy changed version (for example failure flag on at start-up), logged as new version | Roll back to previous version |

The script must undo the fault itself at the end of the duration, even if something fails part-way, and print exact start and end times as JSON.

### Feature 5: Decoy changes
- In about one third of all runs (including some normal runs), make a harmless change (restart or version bump with no real difference) on a random service.
- Why: without decoys, "a change happened" would always mean "this is the cause", and change evidence would look unrealistically good.
- The decoy marker lives **only** in label.json, never in changes.csv, features or the change_events table.

### Feature 6: Automated experiment runner
Steps for every run:
1. Start the demo if needed and wait until all services are healthy.
2. Warm-up with normal traffic.
3. Normal window: record a few minutes of normal behaviour (baseline).
4. Pick a fault type and target; call Teja's script; record fault start and end.
5. Recovery: undo fault, wait until all services are healthy.
6. Call Manideep's exporters for the whole time range; write meta.json.
7. Add a line to run_log.csv: run ID, fault, target, result (ok or failed), reason if failed.
Also include some normal runs with no fault.

### Feature 7: Ground truth
label.json holds: run ID, root-cause service (or "none" for normal run), fault type, injection start and end time. Built from the runner's records, never by hand. 10% of runs are hand-checked against Jaeger traces.

### Feature 8: Dataset and features
- One row per (run_id, candidate service). About 15 services means about 15 rows per run, one positive (label 1).
- Columns carry a source prefix so ablation is easy:

| Prefix | Source | Example features |
|---|---|---|
| m_ | Metrics | p95 latency ratio, error-rate change, CPU/memory change, restarts |
| l_ | Logs | change in error/warning count, new error messages |
| t_ | Traces | error spans started by this service, own time vs downstream wait, failing outgoing calls |
| d_ | Dependencies | number of callers/callees, how many neighbours are anomalous |
| c_ | Changes | change on this service in last N minutes (yes/no), minutes since last change, change type |

- run_id, service and label have no prefix.
- **Never features:** fault type, target service name, anything from label.json, decoy marker.
- Output: data/dataset_v1.csv and docs/data_dictionary.md (meaning, unit, source, calculation for every column).

### Feature 9: ML models
| Model | Role |
|---|---|
| Random Forest Classifier | Probability that a service is the root cause |
| XGBoost Classifier | Same, with gradient boosting |
| XGBRanker | Learns to rank services within each run (each run is one query group) |

### Feature 10: Ranking
Score every service in a run, sort high to low, show Top 3 on the dashboard.

### Feature 11: SHAP
TreeExplainer on the best model; top 5 features of the top 3 ranked services saved as one JSON per run; feature names converted to plain words. SHAP explains the model, it does not prove causation.

### Feature 12: Evaluation
- Top-1: true cause ranked first.
- Top-3: true cause within first three.
- MRR = (1/N) x sum of 1/rank_i over N fault runs. Normal runs are excluded.
- Additional dimensions (Teja): evidence consistency, dependency-based identification, change association (including wrongly blaming decoys).

### Feature 13: Ablation
| Experiment | Features |
|---|---|
| A | Metrics only |
| B | Metrics + Logs |
| C | Metrics + Logs + Traces |
| D | + Dependencies |
| E | + Changes (full model) |

Also remove one group at a time (m_, l_, t_, d_, c_) and train with only one group. The c_ row answers the research question.

### Feature 14: Dashboard (React)
1. Incident list (run ID and time; fault type hidden).
2. Incident detail with ranked services and scores (top highlighted).
3. Evidence panel (top 3 to 5 pieces in plain words).
4. SHAP chart.
5. "Reveal true cause" button.
6. Experiment history.

### Feature 15: Database
Tables: services, service_dependencies, fault_types, runs, fault_injections, change_events, labels, models, predictions, evidence. The decoy flag stays with labels only.

# 7. Features vs Technologies

| Feature (what) | Technology (how) |
|---|---|
| Microservice environment | OpenTelemetry Demo, Docker, Docker Compose |
| Fault injection | Python (argparse, subprocess), Docker CLI, tc netem or Toxiproxy, flagd flags |
| Telemetry collection | OpenTelemetry Collector, Prometheus, Jaeger |
| Dataset generation | Pandas, NumPy |
| Root-cause identification | scikit-learn Random Forest, XGBoost |
| Root-cause ranking | XGBRanker |
| Explainability | SHAP |
| Backend APIs | FastAPI + Uvicorn |
| Data storage | MySQL (or SQLite) with SQLAlchemy |
| Dashboard | React + Vite, Recharts |
| Testing | Pytest |
| Diagrams | draw.io, StarUML |
| Version control | Git + GitHub |

# 8. Complete Technology Stack (All Free)

| Layer | Tool | Cost |
|---|---|---|
| Language | Python 3 | Free |
| Microservices | OpenTelemetry Demo | Free (Apache-2.0) |
| Containers | Docker Desktop (WSL 2 on Windows), Docker Compose | Free for students and personal use |
| Metrics | Prometheus | Free |
| Traces | Jaeger | Free |
| Dashboards (optional, for exploring) | Grafana | Free |
| Fault tools | docker CLI, tc netem, Toxiproxy, flagd | Free |
| Data | Pandas, NumPy | Free |
| ML | scikit-learn, XGBoost | Free |
| Explainability | SHAP | Free |
| Backend | FastAPI, Uvicorn, SQLAlchemy | Free |
| Database | MySQL (or SQLite, built into Python) | Free |
| Frontend | React, Vite, Recharts | Free |
| Testing | Pytest | Free |
| Version control | Git, GitHub | Free |
| Diagrams | draw.io, StarUML (free version) | Free |
| Hosting | Local laptops and lab machine only | No cloud needed |

**Hardware note:** each laptop should have at least 16 GB RAM (OpenTelemetry Demo is heavy). The lab machine must also have enough disk. Measure one run folder's size and multiply by 240+.

**Stack decisions to confirm with the guide:**
- Flask to **FastAPI** [Stack change].
- Flask templates to **React frontend** [Stack change].
- MySQL (approved) or SQLite (allowed if guide agrees). PostgreSQL would be another change.
- Use SQLAlchemy so switching database later is easy.

# 9. System Architecture and Data Flow

```
OpenTelemetry Demo (Docker)  -->  Fault Injector (Teja)
        |                              |
        v                              v
Telemetry: Prometheus (metrics), Jaeger (traces), logs      Change events (changes.csv)
        |                              |
        +--------------> Experiment Runner (Pavan) <------+
                               |
                      runs/Rxxxx folder (meta, changes, label, metrics, traces, logs)
                               |
                      Exporters + Feature builder (Manideep)
                               |
                      dataset_v1.csv  --> MySQL/SQLite
                               |
                 Models: RF, XGBoost, XGBRanker (Ananya) + 2 baselines
                               |
                       SHAP explanations (JSON)
                               |
            FastAPI (Pavan)  <--  Database  -->  React Dashboard
```

## 9.1 Run folder layout (agree by Wed 23 Dec)

```
runs/R0001/
  meta.json      run ID, fault type, target, window start/end   (Pavan)
  changes.csv    every config change or deployment               (Teja)
  label.json     true root-cause service, decoy marker          (Teja)
  metrics.csv    time, service, metric, value                   (Manideep)
  traces.json    traces for the time window                     (Manideep)
  logs/          service logs for the time window               (Manideep)
```

## 9.2 Project folder layout (GitHub repository)

```
env/  faults/  telemetry/  data/  models/  api/  frontend/  database/  runs/  docs/ (diagrams/)  README.md
```

## 9.3 Contracts between members (fix these early)

| Contract | Rule |
|---|---|
| Identifiers | Same run_id (R0001 format), same service names, same timestamps (one time zone, UTC recommended) everywhere |
| Fault script call | python faults/inject.py --fault TYPE --target SERVICE --duration SECONDS, prints JSON with start and end time |
| Exporter functions | export_metrics, export_traces, export_logs each take (start, end, out_dir) and return number of rows or files saved; zero means run failed |
| Model output | Ranking per run: run_id, service, score, rank; SHAP JSON per run: top 5 features of top 3 services in plain words |
| Leakage rule | Fault type, target, label fields, decoy marker never enter features or changes.csv |
| Dataset freeze | After 21 Jan columns change only with guide approval and become dataset v2 |

## 9.4 FastAPI endpoints (proposed)

| Method | Endpoint | Purpose |
|---|---|---|
| GET | /health | Backend health |
| GET | /services | List services |
| GET | /experiments | List runs |
| GET | /experiments/{run_id} | Run details |
| POST | /experiments/run | Start an experiment (handled by runner or background worker) |
| GET | /incidents/{run_id}/ranking | Ranked root causes |
| GET | /incidents/{run_id}/evidence | Supporting evidence |
| GET | /incidents/{run_id}/explanation | SHAP explanation |
| GET | /incidents/{run_id}/ground-truth | Reveal true cause (only after prediction is shown) |
| GET | /models | List models |

Model training is offline. The API loads the saved best model for inference. Enable CORS in FastAPI so the React app can call it.

# 10. Team Roles and Ownership

| Member | Owns |
|---|---|
| **Pavan (Team Lead)** | GitHub repo, OpenTelemetry Demo setup, experiment runner, lab campaign, FastAPI backend, React dashboard, final demo, report merge, architecture, component, deployment and sequence diagrams, user manual |
| **Teja** | Fault catalogue, six injection scripts, change-event logger and decoys, labels, dependency-graph baseline, multi-dimensional evaluation, state chart, test plan and test cases |
| **Manideep** | Signals list, exporters, loader, features, dataset v1, data dictionary, anomaly-score baseline, ablation, ER diagram, database, class diagram |
| **Ananya** | Problem formulation, literature review and novelty, metric functions, grouped split, XGBRanker, RF, XGBoost, leakage check, SHAP, SRS, use case and activity diagrams |

## 10.1 Who depends on whom

| Provider | Gives | To | By |
|---|---|---|---|
| Pavan | Running demo and setup guide | Everyone | 17 Dec |
| Pavan | Run-folder layout and runner calling their scripts | Teja, Manideep | 24 Dec |
| Pavan | Campaign data (240+ runs) and run log | Manideep, Teja | 21 Jan |
| Pavan | Merged report and PPT | Guide | 11 Feb |
| Teja | Six injection scripts, common format | Pavan | 24 Dec |
| Teja | Change-event logger | Pavan, Manideep | 31 Dec |
| Teja | labels.csv (10% hand-checked) | Manideep, Ananya | 21 Jan |
| Teja | Multi-dimensional evaluation results | Pavan (report) | 4 Feb |
| Manideep | Exporters | Pavan | 24 Dec |
| Manideep | dataset_v1.csv and data dictionary | Ananya, Teja | 21 Jan |
| Manideep | Per-service anomaly scores | Teja (dependency baseline) | 21 Jan |
| Manideep | Ablation table and chart | Pavan (report) | 4 Feb |
| Ananya | Literature table and novelty | Guide, Pavan | 17 Dec |
| Ananya | Metric functions and grouped split | Teja, Manideep | 24 Dec |
| Ananya | Best model and training script | Manideep (ablation) | 28 Jan |
| Ananya | Rankings and SHAP files | Pavan (screen), Teja (evaluation) | 4 Feb |

## 10.2 Dependency chain in one line

Pavan's demo -> Teja's faults and Manideep's exporters -> Pavan's runner -> campaign data -> Teja's labels + Manideep's features -> dataset v1 -> Ananya's models -> SHAP -> Pavan's dashboard -> demo.

If any link slips, everything after it slips. That is why weeks 2 to 4 (demo, faults, exporters, runner) are critical.

# 11. Week-wise Plan (Who Does What)

Weekly rhythm: Wednesday first 15 minutes = stand-up (what will I finish by Thursday, what do I need from others). Rest of Wednesday = build and test. Thursday until review = finish and commit to GitHub. Thursday last hour = live review with guide. Between Thursday and next Wednesday = reading, writing, small fixes at home.

## Before Wed 9 Dec (Preparation)
- Everyone: read own Work Plan, install Git and Docker Desktop, print and file the Work Plan.
- Pavan: create the GitHub repository and add all members and the guide.
- Study first: Pavan (Git, Docker Compose, OTel Demo docs, Python scripting, FastAPI basics, React basics); Teja (Docker, flagd failure flags, tc netem/Toxiproxy, argparse, networkx); Manideep (telemetry types, Collector, PromQL, Jaeger API, pandas); Ananya (ranking metrics, GroupKFold, RF/XGBoost/XGBRanker, SHAP, finding papers via DOI).

## Week 1 (Wed 9 - Thu 10 Dec) | Phase 0: Kick-off and corrections
| Member | Wednesday | Thursday | Show at review |
|---|---|---|---|
| Pavan | Create repo with env/, faults/, telemetry/, data/, models/, docs/ and README; add members and guide; teach clone, commit, push | Correct abstract and zeroth-review slides (Teja's surname, author names for reference [1], missing full stop, abstract wording matched to objectives); install Docker Desktop | Repo with one commit from every member; corrected files in docs/ |
| Teja | Install Docker and Git, first commit; read demo failure-flag docs | List every built-in failure flag and map to the six fault types; note which need another method | docs/flags_note.md |
| Manideep | Install Docker and Git, first commit; start demo with Pavan, open Grafana and Jaeger | List signals per service: request rate, error rate, latency p50/p95/p99, CPU, memory, restarts, log error counts, trace span errors and durations | docs/signals.md |
| Ananya | Install Git, first commit; write problem-formulation slide | Present to guide and correct; read three papers already in the deck | Problem-formulation slide approved |

Dependencies: Manideep needs Pavan to start the demo together. Everyone needs the repo from Pavan.
Problem-formulation slide must answer: (1) one sample = one (run, service) pair, (2) label = 1 if injected root cause else 0, (3) ranking = sort model scores per run, (4) split = by run ID, about 70/30 or 5-fold GroupKFold, (5) judged by Top-1, Top-3, MRR against two baselines.

## Week 2 (Wed 16 - Thu 17 Dec) | Phase 1: Setup and literature
| Member | Wednesday | Thursday | Show at review |
|---|---|---|---|
| Pavan | Clone OTel Demo, start with Docker Compose; open web store, Jaeger, Grafana; note RAM and CPU | Start on second laptop (Manideep's); write docs/setup.md; make docs/services.csv (every service and who it calls) | Demo live on two laptops; setup guide; service list |
| Teja | Write fault catalogue draft | Inject two faults by hand on the running demo and watch symptoms in Jaeger and Grafana; review catalogue with guide | docs/fault_catalogue.md approved |
| Manideep | Check every listed signal exists; write one PromQL query per metric | Export one normal 10-minute run: metrics CSV, traces JSON, logs files | Sample files in data/samples/ |
| Ananya | Find at least 5 more papers (Eadro ICSE 2023, Nezha ESEC/FSE 2023, one benchmark paper, one software-change paper, one recent AIOps/RCA survey); verify each by DOI | Build literature table (title, venue, year, DOI, method, result, gap); rewrite novelty statement | Literature table (8+ papers), new novelty statement, corrected references |

Dependencies: Teja and Manideep both need Pavan's running demo. Fault catalogue for each fault: 2-3 target services, expected symptoms, duration, how to confirm the fault really happened.

## Week 3 (Wed 23 - Thu 24 Dec) | Phase 2: Fault injection pipeline
| Member | Wednesday | Thursday | Show at review |
|---|---|---|---|
| Pavan | Agree run-folder layout with Teja and Manideep; write runner skeleton | Plug in one fault script and the exporters; three test runs | Runner completes one full run with a fault and saves its folder |
| Teja | Scripts for service crash, DB/cache failure, network delay (inject and undo) | Scripts for API timeout, configuration error, bad deployment; test all six once | All six scripts work through one command format |
| Manideep | Turn exports into three functions (start, end, out_dir) | Test on Pavan's test runs; agree file names in run folder | Exporters called by the runner |
| Ananya | Set up Python environment; write Top-1, Top-3, MRR functions | Write grouped split by run ID; test on a small made-up dataset | Code in models/ with passing tests |

Documents due: Ananya SRS draft (Thu 24 Dec).
Dependencies: Pavan's runner needs Teja's scripts and Manideep's exporters. Teja and Manideep need the agreed folder layout from Pavan first (Wednesday).

## Week 4 (Wed 30 - Thu 31 Dec) | Phase 2 continued
| Member | Wednesday | Thursday | Show at review |
|---|---|---|---|
| Pavan | Plug in all six scripts; random choice of fault type and target; error handling; run log | Run 20 pilot runs; check every folder is complete | 20 pilot run folders and run log |
| Teja | Build change-event logger and decoy changes | Help Pavan run pilots and fix failing scripts | changes.csv in every pilot run, decoys in about a third of runs |
| Manideep | Check exports in pilot runs; fix missing or empty files | Write loader that reads one run folder into pandas tables | Exports in all 20 pilot runs, plus loader |
| Ananya | Write XGBRanker training code, one query group per run | Script to produce results table (mean +/- spread across folds); home: read about SHAP | Ranker and results-table code ready |

Documents due: Ananya use case diagram; Pavan system architecture diagram.

## Week 5 (Wed 6 - Thu 7 Jan) | Phase 3: Data collection
| Member | Wednesday | Thursday | Show at review |
|---|---|---|---|
| Pavan | Fix pilot problems; with guide's permission set up lab machine for unattended campaign; check free disk | Start campaign, check first 10 runs; check progress remotely at home | Campaign running, 60+ runs complete |
| Teja | Write label builder (label.json from meta.json) | Check pilot labels by hand against Jaeger traces | Labels for all runs so far |
| Manideep | Design the features | Compute features on pilot runs; start data dictionary | Pilot features and draft data dictionary |
| Ananya | Run all models on Manideep's pilot features to find bugs early | Write down what looks wrong; tell Manideep and Teja | First rough Top-1 on pilot features, plus issues list |

Documents due: Ananya activity diagram; Teja state chart (Idle, Warm-up, Normal window, Fault injected, Recovery, Exported, Labelled, plus Failed); Manideep ER diagram and schema design.
Dependencies: Ananya needs Manideep's features; Manideep needs the labels and run folders.

## Sankranti (13 - 14 Jan): no session
Campaign keeps running on the lab machine. Home work: Teja reviews scripts; Manideep finishes data dictionary draft; Ananya drafts literature chapter; Pavan checks progress remotely.

## Week 6 (Wed 20 - Thu 21 Jan) | Phase 3: Dataset v1
| Member | Wednesday | Thursday | Show at review |
|---|---|---|---|
| Pavan | Check run count per fault type; re-run failed runs | Close campaign; hand data and run log to Manideep and Teja | At least 240 runs (40 per fault type) and final run log |
| Teja | Build labels.csv for all campaign runs | Hand-check 10% of runs at random; record every mismatch and fix the cause | labels.csv with same count as run log, plus check report |
| Manideep | Compute features for all campaign runs | Join with Teja's labels; freeze dataset_v1.csv and data dictionary | dataset_v1.csv and data_dictionary.md frozen |
| Ananya | Run leakage check on dataset v1 (no run in both train and test; single-column models; no answer-revealing columns) | Report class balance; re-check after Manideep fixes | Leakage and class-balance check report |

Documents due: Manideep database created and loaded (runs, change events, labels) with counts matching run log; Pavan component and deployment diagrams; Teja test plan with test-case template.
Dependencies: this is the biggest handoff. Pavan -> Manideep and Teja -> Manideep -> Ananya, all inside two days. Plan to finish earlier than Wednesday if possible.

## Week 7 (Wed 27 - Thu 28 Jan) | Phase 4: Models and baselines
| Member | Wednesday | Thursday | Show at review |
|---|---|---|---|
| Pavan | Design the output screen (incident list, ranked services, evidence panel); agree model-output file format with Ananya | Build first version with dummy rankings (FastAPI + React) | Output screen working with dummy data |
| Teja | Build service graph from traces (caller to callee) | Run dependency-graph baseline using Ananya's metric functions | Baseline Top-1, Top-3, MRR on test set |
| Manideep | Build anomaly-score baseline (rank services by largest deviation from normal) | Evaluate with Ananya's metric functions on test set | Baseline Top-1, Top-3, MRR |
| Ananya | Train Random Forest, XGBoost classifier and XGBRanker with 5-fold grouped CV plus a small tuning search | Compare with both baselines in one table; pick best by mean MRR; save it | Results table and saved best model |

Documents due: Pavan two sequence diagrams (experiment run; viewing an RCA result); Manideep class diagram and predictions plus SHAP evidence stored in database.
Rules: same seed and same 5 folds for every model and baseline; report mean +/- spread; keep tuning small and record every setting; give Manideep the exact settings for ablation.

## Week 8 (Wed 3 - Thu 4 Feb) | Phase 5: Evaluation and explainability (results frozen)
| Member | Wednesday | Thursday | Show at review |
|---|---|---|---|
| Pavan | Connect real model output and SHAP files; output screen reads from the database | Write live demo script (inject, collect, rank, show); rehearse twice | Live end-to-end demo with real model |
| Teja | Write the three evaluation definitions with formulas (guide approval on Wed 3 Feb) | Compute them for best model and both baselines | Multi-dimensional evaluation table |
| Manideep | Run ablation experiments (remove one group at a time, and only one group at a time) | Make ablation table and bar chart of MRR drop | Ablation table and chart |
| Ananya | Run SHAP on best model; top 5 features per ranked service | Export JSON for Pavan's screen and Teja's evaluation; make summary plot | SHAP explanations visible in the demo |

Documents due: Teja at least 25 executed test cases; Ananya final SRS; Pavan output screen reading from the database.
Evaluation definitions: evidence consistency (do top SHAP features match the expected symptoms of the fault), dependency-based identification (true upstream cause ranked above affected downstream services), change association (related change among top evidence; how often a decoy service is wrongly blamed).
Dependencies: Manideep's ablation needs Ananya's best model settings. Teja's evaluation needs Ananya's rankings and SHAP output. Pavan's demo needs all of them.

## Week 9 (Wed 10 - Thu 11 Feb) | Phase 6: Report and mock review
| Member | Wednesday | Thursday | Show at review |
|---|---|---|---|
| Pavan | Merge everyone's chapters in department format; build final PPT from everyone's slides | Run mock review (Thu 11 Feb, full rehearsal) | Report draft, final PPT, mock review done |
| Teja | Write fault injection, evaluation and testing chapters; slides | Mock review: present own part | Chapters and slides handed to Pavan |
| Manideep | Write telemetry, dataset, ablation and database chapters; slides | Mock review: present own part | Chapters and slides handed to Pavan |
| Ananya | Write introduction, literature, models, results chapters; slides | Mock review: present own part | Chapters and slides handed to Pavan |

Documents due: Pavan user manual and installation guide, merged report.

## Week 10 (Wed 17 - Thu 18 Feb) | Phase 7: Final fixes
| Member | Wednesday | Thursday | Show at review |
|---|---|---|---|
| Pavan | Apply mock-review feedback; **submit final report to guide on Wed 17 Feb** | Dress rehearsal; record backup video of full demo | Report submitted, backup video recorded |
| Teja, Manideep, Ananya | Fix what the mock review found | Dress rehearsal | Ready for final review |

## Final Review: Sat 20 Feb 2027
Everyone presents their own part and must be able to explain the **whole system**.

# 12. Documentation, UML and Database Deliverables

Diagrams are drawn in draw.io or StarUML; commit source file and PNG export to docs/diagrams/. Each diagram must match the code actually built.

| Due (Thu) | Owner | Deliverable |
|---|---|---|
| 24 Dec | Ananya | SRS draft |
| 31 Dec | Ananya | Use case diagram |
| 31 Dec | Pavan | System architecture diagram |
| 7 Jan | Ananya | Activity diagram of the full RCA workflow |
| 7 Jan | Teja | State chart diagram of an experiment run |
| 7 Jan | Manideep | ER diagram and database schema design |
| 21 Jan | Manideep | Database created and loaded (runs, change events, labels) |
| 21 Jan | Pavan | Component and deployment diagrams |
| 21 Jan | Teja | Test plan with test-case template |
| 28 Jan | Pavan | Two sequence diagrams |
| 28 Jan | Manideep | Class diagram; predictions and SHAP evidence stored in database |
| 4 Feb | Pavan | Output screen reading from the database |
| 4 Feb | Teja | At least 25 test cases executed with results |
| 4 Feb | Ananya | Final SRS matching the built system |
| 11 Feb | Pavan | User manual, installation guide, merged report |

## 12.1 Final report chapters and writers

| Chapter | Writer |
|---|---|
| Abstract, Introduction, Literature Survey | Ananya |
| System Analysis (existing and proposed system, feasibility) and SRS | Ananya |
| System Design: architecture and UML | Pavan, with each member's own diagrams |
| Database Design: ER, schema, sample queries | Manideep |
| Implementation: environment, fault injection, telemetry, dataset, models | Pavan, Teja, Manideep, Ananya (own modules) |
| Testing: test plan, cases, results | Teja |
| Results and Discussion: model comparison, ablation, multi-dimensional evaluation, SHAP | Ananya, Manideep, Teja |
| Conclusion and Future Scope | Pavan |
| References | Ananya |
| Appendix: user manual, sample code, screenshots | Pavan |

# 13. How to Start and Connect Everything (Practical Guide)

## 13.1 Pavan: Day-1 steps
1. Install Docker Desktop (Windows: enable WSL 2). Check 16 GB RAM.
2. Create the GitHub repo with the folder structure and README; add all members and the guide; protect main or agree a branch rule.
3. Teach clone, add, commit, push, pull, simple merge conflict. Everyone makes a first commit from their own account.
4. Clone the OpenTelemetry Demo, run `docker compose up -d`, check `docker compose ps`. Open the web store, Jaeger, Grafana.
5. Note RAM and CPU; write docs/setup.md and docs/services.csv.
6. Prepare FastAPI skeleton (`/health`) and a Vite React skeleton early so the integration path exists.

## 13.2 Order in which things must be connected
1. **Demo runs** on two laptops (17 Dec).
2. **One fault** injected manually, symptoms visible in Jaeger and Grafana.
3. **Exporters** produce metrics.csv, traces.json, logs for a time window.
4. **Runner** calls fault script plus exporters, writes meta.json and run_log.csv (24 Dec).
5. **Change logger** writes changes.csv; label builder writes label.json.
6. **Pilot of 20 runs**, every folder complete (31 Dec).
7. **Campaign** on lab machine (7 Jan onward); count runs per fault type each session.
8. **Feature builder** turns run folders into dataset rows; join with labels; freeze v1 (21 Jan).
9. **Load database** from run folders and labels.
10. **Models and baselines** use the same folds; best model saved.
11. **SHAP JSON** per run; predictions and evidence stored in database.
12. **FastAPI** reads rankings and evidence from the database; **React** shows them.
13. **Demo script**: inject -> collect -> features -> predict -> explain -> display -> reveal.

## 13.3 Campaign planning (240+ runs)
- 6 fault types x 40 runs = 240, plus normal runs and re-runs of failed ones.
- One run is roughly 10 to 15 minutes (warm-up, normal window, fault, recovery, export), so 240 runs is about 40 to 60 hours of continuous running. Plan the lab machine early.
- Measure one pilot folder size and multiply for disk planning.
- Run the runner so it survives logout (scheduled task or terminal multiplexer such as tmux).
- Confirm with the guide whether failed runs count toward 240.
- Keep a backup of the repository and dataset on a second machine or shared drive.

## 13.4 Dataset size caution
About 240 positive rows among about 3,600 rows is small. Always use grouped cross-validation and report mean +/- spread. Include normal runs, but exclude them from Top-k and MRR.

## 13.5 Testing at three levels (Teja collects 25+ cases)
- Unit: each fault script inject and undo, exporters return non-empty data, feature calculation, MRR function, API input validation.
- Integration: runner with scripts and exporters, labels joined with telemetry, API reads predictions from the database.
- System: the full end-to-end demo.

## 13.6 Git working method
- Commit often from your own GitHub account; work counts only if committed before the Thursday review starts.
- Short-lived branches per member and pull requests, or direct commits if the guide prefers (ask).
- Never commit large run folders or secrets; keep data in data/ with a clear .gitignore and share campaign data through the shared drive.

# 14. Rules, Accountability and Weekly Sign-off

1. **Show, don't tell:** every Thursday each member runs their own deliverable live.
2. **Commit before review** from your own GitHub account.
3. **Weekly signature:** guide signs only if every member showed the deliverable. Unsigned = missed deadline.
4. **Missed deadline:** finish at home and show at the next Wednesday stand-up; guide records in Remarks.
5. **Two missed deadlines:** discussed individually, considered in internal assessment.
6. **Blocked more than one working day:** message guide and Team Lead immediately.
7. **Attendance:** absence without informing the guide counts as a missed deadline.
8. **Everyone knows the whole project:** any member can be asked about any part.
9. **Project File:** print your Work Plan, keep in a labelled folder (name, roll number, "B-12"). Pavan collects all four files every Thursday morning from the guide's office and returns them after review.

## 14.1 Pavan's Team Lead routine
- Run the 15-minute stand-up each Wednesday.
- Thursday morning: check everyone's commits; warn the guide if anyone will miss a deadline.
- Collect and return the four project files each Thursday.
- Keep backups of repo and dataset.

# 15. Evaluation Method and Research Rules

## 15.1 Research questions
- **RQ1:** How effectively can ML models identify and rank root causes in a microservice environment?
- **RQ2:** Which of Random Forest, XGBoost and XGBRanker ranks best?
- **RQ3:** Does adding software-change information improve root-cause identification?
- **RQ4:** Can SHAP give understandable evidence for why a service is ranked as a root cause?

## 15.2 Results table (final)
Random Forest, XGBoost, XGBRanker, anomaly-score baseline, dependency-graph baseline: Top-1, Top-3, MRR as mean +/- spread over the 5 folds.

## 15.3 Experiment rules
- Fixed random seed, recorded.
- Same 5 folds for all models and baselines; split by run ID.
- Check class balance.
- Exclude fault target, fault type, labels and decoy markers from inputs.
- Keep test data untouched during tuning; choose best model by mean MRR.
- Save model settings and results.
- Do not claim diagnosis-time reduction unless measured.
- SHAP and recent changes are evidence, not proof of causality.

# 16. Risks and Prevention

| Risk | Impact | Prevention |
|---|---|---|
| Demo too heavy for laptops | Cannot run experiments | 16 GB RAM, use lab machine, note usage early |
| Missing or empty telemetry | Incomplete dataset | Exporters return counts; runner marks run failed |
| Wrong labels | Misleading results | Build from runner records; hand-check 10% |
| Data leakage | Fake high accuracy | Grouped split, leakage check, no label-like columns |
| Too little data | Weak models | Finish campaign on time, include re-runs |
| Decoys mislead model | False blame | Evaluate decoy errors explicitly |
| Service does not recover | Later runs invalid | Automatic undo plus health check before next run |
| Timestamp mismatch | Wrong evidence correlation | One time zone, same clock source |
| Overfitting | Poor unseen performance | GroupKFold, small controlled tuning |
| Integration delay | Late dashboard | Define file formats, DB schema and API contracts early |
| Campaign interrupted over holidays | Fewer than 240 runs | Get lab machine permission and power backup early; check remotely |
| Week 5-8 overload | Missed deadlines | Finish runner by Week 4; build dashboard skeleton early |

**Limitation to state in the report:** results come from controlled fault injection in the OpenTelemetry Demo and are not proven for all production systems.

# 17. Questions to Confirm with the Guide (by 10 Dec)

1. FastAPI instead of Flask: approved?
2. React frontend instead of Flask templates: approved?
3. MySQL or SQLite (PostgreSQL only if guide agrees).
4. Must MHP-RCA itself be reproduced as a baseline, or are two simple baselines enough?
5. Do failed or incomplete runs count toward the 240?
6. Which lab machine and who gives access, including through Sankranti?
7. Exact algorithms expected for the two baselines.
8. Git workflow: individual branches or direct commits?
9. When should the draft report be shared before 17 Feb?
10. Does the guide attend the Wednesday stand-up?

# 18. Final Review Checklist

- [ ] Live end-to-end demo: inject a fault, collect telemetry, show ranked root causes with evidence
- [ ] Backup screen recording of the demo
- [ ] Dataset v1 with data dictionary, labels and run log (240+ runs, 40 per fault type)
- [ ] Results table: Random Forest and XGBoost (plus XGBRanker) against both baselines (Top-1, Top-3, MRR)
- [ ] Ablation table showing each evidence source's contribution
- [ ] Multi-dimensional evaluation and SHAP explanations
- [ ] Literature review of 8+ papers with a novelty statement that matches the results
- [ ] Final report (soft copy) reviewed by the guide
- [ ] Final PPT with each member presenting own part
- [ ] GitHub repository with README, setup steps, commit history for every member
- [ ] SRS, UML diagrams (use case, activity, class, sequence, state chart, component, deployment) and system architecture diagram
- [ ] ER diagram, database schema and loaded database
- [ ] Test plan and executed test cases (25+)
- [ ] User manual and installation guide
- [ ] Every member can explain the whole system

# 19. Key Dates

| Date | Event |
|---|---|
| Wed 9 Dec 2026 | Project sessions start |
| Thu 10 Dec | First review (repo, corrected abstract and slides) |
| Thu 17 Dec | Demo live on two laptops, fault catalogue, literature table |
| Thu 24 Dec | One full run with a fault; six scripts; exporters |
| Thu 31 Dec | 20 pilot runs, change-event logger |
| Thu 7 Jan | Campaign running, 60+ runs, rough model result |
| 13-14 Jan | Sankranti (no session; campaign continues) |
| Thu 21 Jan | 240+ runs, dataset v1 frozen |
| Thu 28 Jan | Models and baselines compared; output screen with dummy data |
| Thu 4 Feb | Ablation, SHAP, live end-to-end demo; results frozen |
| Thu 11 Feb | Mock review |
| Wed 17 Feb | Final report submitted |
| Thu 18 Feb | Dress rehearsal |
| Sat 20 Feb 2027 | Final review |
