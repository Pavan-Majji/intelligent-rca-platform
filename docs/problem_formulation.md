# Problem Formulation

## 0. Revised Abstract Draft (Review 1 — A-3)

Modern microservice architectures generate high-volume metrics, logs, and traces, yet diagnosing production incidents manually remains slow and error-prone during cascading failures and historical outages. Prior root-cause analysis work such as MHP-RCA (Z. Zhang et al., 2026, *Information and Software Technology*, vol. 189, art. 107938, DOI: `10.1016/j.infsof.2025.107938`) models causal relationships using multivariate Hawkes processes over metrics and audit logs, but leaves open questions around distributed trace coverage, software-change and deployment evidence, and distinguishing non-pausing timeout/latency faults (exact page/section citations verified against the MHP-RCA PDF in `docs/literature_review.md`). We formulate root-cause localization as a per-run service ranking task over controlled fault-injected runs combining telemetry, service dependencies, and software-change events (with leakage-safe decoys), evaluated on fault runs using Top-1, Top-3, and MRR with SHAP explanations on a lightweight FastAPI, React, and approved database stack.

## 1. Problem Statement & Overview
Modern cloud-native applications are built using distributed microservices that continuously interact with one another. When a single service experiences a failure (such as high CPU/memory saturation, latency spikes, or database connection drops), the fault rapidly propagates across upstream and downstream dependencies. As a result, multiple connected services exhibit abnormal metrics, error logs, and delayed traces simultaneously—even though only one service is the true origin of the failure.

Furthermore, routine operational events such as harmless container restarts or minor configuration changes act as "decoys" that can mislead traditional monitoring tools into assigning false blame. Therefore, the core objective of this project is:

> **How can we automatically identify, rank, and explain the true root cause service in a microservice application when multiple connected services show abnormal behavior at the same time, while avoiding false blame from harmless operational decoys?**

To solve this, we formulate Root Cause Analysis as a **supervised learning-to-rank problem** over multi-modal telemetry data (metrics, logs, traces, service dependencies, and recent software changes) rather than relying solely on manual threshold alerts.

## 2. The 5 Core ML Formulation Points

1. **Sample Representation — `(run_id, candidate_service)` Pair**
   * Each fault-injection experiment or incident window is treated as a distinct execution run (`run_id`).
   * Within a single run, every microservice in the architecture (~15 services) is represented as a separate candidate row: `(run_id, candidate_service)`.
   * Each row contains engineered domain features across five modalities: metrics (`m_`), logs (`l_`), traces (`t_`), dependency topology (`d_`), and software/deployment changes (`c_`).
   * Ground-truth metadata (such as injected fault type, target service identifiers, and decoy flags) are strictly excluded from input features to prevent target leakage.

2. **Target Label — Binary Classification (`1` or `0`)**
   * For each `(run_id, candidate_service)` sample, the target label is assigned as **`1`** if that specific service is the true injected root cause of the failure, and **`0`** for all other healthy or symptom-affected services in that run.
   * **Normal (no-fault) runs (O-7):** Planned baseline runs with no fault injected (labelled `0` across all candidate services and tagged with `fault_type=none` / normal run prefix) are used during feature engineering and false-positive checks, while being strictly excluded from Top-k and MRR ranking calculations. *(Exact planned count of normal runs to be confirmed with team lead / campaign plan before full execution.)*

3. **Ranking Objective — Score-Based Ordering per Run**
   * Instead of making isolated binary predictions, our models (**Random Forest**, **XGBoost Classifier**, and **XGBRanker**) output a continuous suspicion/relevance score for every candidate service within a given `run_id`.
   * All candidate services inside a single run are sorted in descending order of their predicted scores to generate a ranked list, surfacing the **Top-3 most likely root cause services** along with plain-English **SHAP** feature explanations.

4. **Data Splitting Strategy — Grouped Split by `run_id`**
   * Because all ~15 service rows inside a single run share the same incident timeline and cascading telemetry patterns, splitting rows randomly would allow the same incident to appear in both training and test sets (causing data leakage).
   * To prevent this, we enforce a strict **grouped split by `run_id`** (using ~70/30 train-test split or 5-fold `GroupKFold`), ensuring every run belongs exclusively to either the training set or the validation/test set.

5. **Evaluation Protocol — Ranking Metrics & Baselines**
   * Model performance is evaluated strictly on fault runs using three standard ranking metrics:
     * **Top-1 Accuracy:** The percentage of runs where the true root cause is ranked #1.
     * **Top-3 Accuracy:** The percentage of runs where the true root cause appears within the top 3 ranked services.
     * **Mean Reciprocal Rank (MRR):** Measures how high the true root cause appears on average across all runs, computed as $\text{MRR} = \frac{1}{N} \sum_{i=1}^{N} \frac{1}{\text{rank}_i}$.
   * These results are benchmarked against two non-ML baselines (**anomaly-score ranking** and **dependency-graph traversal**) and validated through ablation studies (evaluating the impact of adding software-change `c_` features).