\# Intelligent Root Cause Analysis for Software Failures

\## Base Paper Comparison, Literature Review and Novelty Statement



\---



\# 1. Base Paper (MHP-RCA) vs Proposed Solution



\## 1.1 Features Used in the Base Paper (MHP-RCA)

**Base paper citation:** Z. Zhang, J. Wang, B. Li, Y. Liu, H. Wu, and P. C. K. Hung, "MHP-RCA: Multivariate Hawkes Process-based Root Cause Analysis in microservice systems," *Information and Software Technology*, vol. 189, art. 107938, 2026 (online Oct 2025), DOI: `10.1016/j.infsof.2025.107938`.



\* Collects system metrics and audit logs to identify failures.

\* Detects abnormal metric behaviour using BIRCH clustering and abnormal audit-log events using DeepLog.

\* Aligns metric events and audit-log events on one timeline.

\* Uses the Multivariate Hawkes Process with Granger causality to infer relationships between anomalous events.

\* Builds a causal graph to represent how failures spread.

\* Uses Personalized PageRank on the causal graph to rank the possible root cause.

\* Evaluates the method on four microservice benchmarks (Bookinfo, Online-Boutique, Sock-Shop, Train Ticket) with 120 injected faults of five types (pod restart, abnormal pod scaling, latency delay, CPU hog, memory leak).

\* Reports AC@1, AC@3, AC@5, AC@10 and Avg@k; the average AC@1 across the four datasets is 27.9%.

\* Does not use distributed traces and does not treat software change or deployment events as an evidence source.

\* Limitations stated by the authors: it relies on high-quality, complete data; its efficiency may degrade as the system grows; and its evaluation covers mainly resource, process and network faults on a limited set of testbeds.



\## 1.2 Additional Features Proposed in Our Solution



\* \*\*Multiple data sources:\*\* metrics and logs plus distributed traces, service dependencies and software change events.

\* \*\*Software change tracking and decoy changes:\*\* every deployment, configuration change and restart is recorded; harmless decoy changes are added in about one third of the runs to test whether the system wrongly blames unrelated changes.

\* \*\*Automated fault injection:\*\* six fault types: service crash, database/cache failure, API timeout, network delay, configuration error and bad deployment.

\* \*\*Automated experiment execution:\*\* fault injection, telemetry collection, recovery and experiment recording are automated, with a target of 240 or more runs (40 per fault type).

\* \*\*Ground-truth labelled dataset:\*\* one row per (run, candidate service), labelled with the injected root-cause service, with a data dictionary and a leakage check.

\* \*\*Machine learning models:\*\* Random Forest, XGBoost and XGBRanker are implemented and compared with two baselines (anomaly-score and dependency-graph).

\* \*\*SHAP explainability:\*\* the top contributing features are shown for each of the top three ranked services.

\* \*\*Performance evaluation:\*\* Top-1, Top-3 and MRR using grouped cross-validation by run ID.

\* \*\*Evidence-source ablation:\*\* model performance is compared using different combinations of metrics, logs, traces, dependencies and change events.

\* \*\*Backend and database:\*\* FastAPI for the backend and MySQL (or SQLite, if approved by the guide) for storing experiments, predictions and evidence.

\* \*\*Dashboard:\*\* a React dashboard showing incidents, the top three ranked services, supporting evidence and explanations.



\## 1.3 Overall Difference

*Note: Differences below reflect architectural contrasts and expected hypotheses, not empirically proven advantages until evaluated on our runs.*



The base paper uses an unsupervised causal-analysis approach (Hawkes process, Granger causality, Personalized PageRank) over metrics and audit logs. Our solution uses a supervised learning-to-rank approach trained on a labelled, fault-injected dataset built from metrics, logs, traces, dependencies and software change events, and explains each ranking with SHAP. Our main question is whether software-change evidence improves root-cause ranking, which we measure through ablation experiments.



| Area | MHP-RCA (base paper) | Our proposed solution |

|---|---|---|

| Approach | Causal inference | Supervised learning-to-rank |

| Input data | Metrics + audit logs | Metrics + logs + traces + dependencies + change events |

| Anomaly detection | BIRCH + DeepLog | Fault-window vs normal-window features |

| Ranking | Personalized PageRank | Random Forest, XGBoost, XGBRanker |

| Explanation | Causal graph | SHAP feature contributions |

| Fault types | Pod restart, pod scaling, latency, CPU hog, memory leak | Service crash, database/cache failure, API timeout, network delay, configuration error, bad deployment |

| Dataset | Four existing benchmark systems | Own labelled, reproducible fault-injected dataset |

| Change evidence | Not used as a data source | Explicit change events with decoys |

| Evaluation | AC@k, Avg@k | Top-1, Top-3, MRR, ablation, multi-dimensional evaluation |

| Output | Ranked anomalous events | Dashboard with ranking, evidence and explanation |



\---



\# 2. Literature Review Comparison Table



\## 2.1 Core comparison table (11 papers)



| # | Paper | Authors | Year | Venue | DOI / Identifier | Data sources | Method | Datasets / benchmarks | Metrics | Main result | Limitation / gap |

|---|---|---|---|---|---|---|---|---|---|---|---|

| 1 | MHP-RCA: Multivariate Hawkes Process-based Root Cause Analysis in microservice systems | Z. Zhang, J. Wang, B. Li, Y. Liu, H. Wu, P. C. K. Hung | 2026 (online Oct 2025) | Information and Software Technology, vol. 189, art. 107938 | 10.1016/j.infsof.2025.107938 | Metrics + audit logs | BIRCH and DeepLog anomaly events, Hawkes process with Granger causality, Personalized PageRank | Bookinfo, Online-Boutique, Sock-Shop, Train Ticket (120 faults) | AC@1/3/5/10, Avg@3/5/10 | Average AC@1 of 27.9%; average improvement of 2.5% in AC@1 and 3.7% in AC@5 over the best baseline | Assumes a static causal graph within the window; asynchronous communication (RabbitMQ in Sock-Shop) disturbs causal inference; depends on high-quality data; efficiency may degrade with system size; limited testbeds; no traces (PDF pp. 2-3: costly code instrumentation / code modifications for tracing context) and no change evidence |

| 2 | Eadro: An End-to-End Troubleshooting Framework for Microservices on Multi-source Data | C. Lee, T. Yang, Z. Chen, Y. Su, M. R. Lyu | 2023 | ICSE 2023, pp. 1750-1762 | 10.1109/ICSE48619.2023.00150 | Traces + logs + KPIs (metrics) | End-to-end multi-task learning that models intra-service behaviour and inter-service dependencies; joint anomaly detection and root cause localization | Two benchmark microservice systems (Train Ticket, Social Network) | HR@k, NDCG@k for localization; precision, recall, F1 for detection | Outperforms state-of-the-art approaches by a large margin; ablation shows the benefit of multi-source data | Needs annotated training data and multi-source collection; cannot handle program-logic bugs; software changes are not an evidence source |

| 3 | Nezha: Interpretable Fine-Grained Root Causes Analysis for Microservices on Multi-modal Observability Data | G. Yu, P. Chen, Y. Li, H. Chen, X. Li, Z. Zheng | 2023 | ESEC/FSE 2023, pp. 553-565 | 10.1145/3611643.3616249 | Metrics + traces + logs | Converts multi-modal data into a homogeneous event representation, mines event-graph patterns and compares fault-free with fault-suffering patterns | Online Boutique, Train Ticket | Top-k accuracy (AC@k) | Localizes root causes at code-region and resource-type level and outperforms compared methods; two ablation studies confirm the value of multi-modal data | Pattern comparison approach, not supervised ranking; no software-change evidence; no SHAP-style feature attribution. Also used as a baseline in MHP-RCA |

| 4 | MULAN: Multi-modal Causal Structure Learning and Root Cause Analysis for Microservice Systems | L. Zheng, Z. Chen, J. He, H. Chen | 2024 | WWW 2024, pp. 4107-4116 | 10.1145/3589334.3645442 (arXiv:2402.02357) | Metrics (KPIs) + logs | Log-tailored language model, contrastive multi-modal causal structure learning, KPI-aware attention, random walk | Product Review, Online Boutique, Train Ticket (metrics and logs only) | PR@k, MRR, MAP@k | Reported by the authors to outperform state-of-the-art baselines on the three datasets | Complex multi-modal model; no traces; no software-change evidence or change-specific ablation. Also used as a baseline in MHP-RCA |

| 5 | CloudRCA: A Root Cause Analysis Framework for Cloud Computing Platforms | Y. Zhang, Z. Guan, H. Qian, L. Xu, H. Liu, Q. Wen, L. Sun, J. Jiang, L. Fan, M. Ke | 2021 | CIKM 2021, pp. 4373-4382 | 10.1145/3459637.3481903 | KPIs (metrics) + logs + topology | Statistical analysis of KPIs, log clustering and a Knowledge-informed Hierarchical Bayesian Network (KHBN) | Incident data from a production cloud platform | Localization accuracy and F1 | Reported by the authors to improve root cause localization over compared baselines on production data | Depends on domain knowledge and topology; evaluated on production data rather than controlled fault injection; no ranking models or change ablation |

| 6 | Robust Failure Diagnosis of Microservice System through Multimodal Data (DiagFusion) | S. Zhang, P. Jin, Z. Lin, Y. Sun, B. Zhang, S. Xia, Z. Li, Z. Zhong, M. Ma, W. Jin, D. Zhang, Z. Zhu, D. Pei | 2023 | IEEE Transactions on Services Computing, vol. 16, no. 6, pp. 3851-3864 | 10.1109/TSC.2023.3282610 (arXiv:2302.10512) | Metrics + logs + traces + deployment data | Embedding and data augmentation of multimodal data; dependency graph built from traces and deployment data; graph neural network for root cause instance localization and failure type determination | Two datasets: an open-source platform (D1) and a commercial bank system (D2, private data) | Root cause instance localization and failure type determination accuracy | Improves root cause instance localization by 20.9% to 368% and failure type determination by 11.0% to 169% over existing methods | Deployment data is used to build the dependency graph, not as software-change events; D2 is a bank system and cannot be reproduced; GNN training cost; no ablation isolating change evidence |

| 7 | RCAEval: A Benchmark for Root Cause Analysis of Microservice Systems with Telemetry Data | L. Pham et al. | 2025 | WWW 2025 Companion (arXiv:2412.17015) | 10.1145/3701716.3715290 | Metrics (RE1); metrics + logs + traces (RE2, RE3) | Open benchmark with fifteen reproducible RCA baselines; service-level and indicator-level labels | Online Boutique, Sock Shop, Train Ticket (RE1, RE2, RE3) | Top-k accuracy at service and indicator level | 735 labelled failure cases covering 11 fault types; baselines tested on Train Ticket (RE2) show moderate performance | Benchmark, not a ranking model; no software-change events and no explanations |

| 8 | MicroRCA: Root Cause Localization of Performance Issues in Microservices | L. Wu, J. Tordsson, E. Elmroth, O. Kao | 2020 | IEEE/IFIP NOMS 2020, pp. 1-9 | 10.1109/NOMS47738.2020.9110353 | Application and resource metrics + service dependency graph | Correlation-weighted attributed service graph with PageRank-based ranking | Microservice benchmark application with injected faults | Precision@k | Localizes faulty services using weighted dependency graph and PageRank | Metrics and call graph only; no logs, traces or change evidence; no learned ranking |

| 9 | Intelligent Root Cause Localization in MicroService Systems: A Survey and New Perspectives | N. Fu, G. Cheng, Y. Teng, G. Dai, S. Yu, Z. Chen | 2025 | ACM Computing Surveys, vol. 57, no. 12, art. 325 | 10.1145/3736755 | Survey of multimodal data collection (metrics, logs, traces) | Reviews AI-based root cause localization workflow: multimodal data collection, intelligent root cause analysis, performance evaluation; proposes an end-to-end framework | Literature published between 2013 and 2024 | Not applicable (survey) | Structured overview and qualitative analysis of AI techniques for root cause localization; lists open challenges and research directions | Survey; its workflow covers multimodal data collection (metrics, logs, traces) and software-change events do not appear as a data source; does not provide a controlled study of software-change evidence |

| 10 | XTreeAD: Explainable Boosting Trees for Anomaly Detection in Cloud-native Services | Liatsas et al. | 2025 | NFV workshop paper, Zenodo preprint (21 Oct 2025) | https://zenodo.org/records/17404492 | Performance and resource-utilization metrics + service-call graph | XGBoost classifier, SHAP attributions per service, dependency-aware ranking over the call graph | A publicly available dataset | Detection precision, localization accuracy, runtime efficiency | Reported to outperform established baselines in detection precision, localization accuracy and runtime efficiency | Metrics only; no logs, traces or change evidence; no learning-to-rank comparison and no evidence-source ablation |

| 11 | Identifying Bad Software Changes via Multimodal Anomaly Detection for Online Service Systems (SCWarn) | N. Zhao, J. Chen, Z. Yu, H. Wang, J. Li, B. Qiu, H. Xu, W. Zhang, K. Sui, D. Pei | 2021 | ESEC/FSE 2021, pp. 527-539 | 10.1145/3468264.3468543 | Heterogeneous multi-source data around software changes | Multimodal learning to detect anomalies after a software change and produce interpretable alerts | Two datasets with various bad software changes (including a large commercial bank) | F1-score, mean time to detect (MTTD) | Empirical study finds about 50.4% of incidents are caused by bad changes; SCWarn achieves 0.95 average F1 and reduces MTTD by 20.4% to 60.7% | Detects whether a change is bad; does not rank root-cause services among services that all show symptoms, and does not combine change evidence with metrics, logs, traces and dependencies in a ranking model |



\## 2.2 Additional papers reviewed



| # | Paper | Authors | Year | Venue | DOI / Identifier | Relevance |

|---|---|---|---|---|---|---|

| 12 | CausalRCA: Causal inference based precise fine-grained root cause localization for microservice applications | R. Xin, P. Chen, Z. Zhao | 2023 | Journal of Systems and Software, vol. 203, art. 111724 | 10.1016/j.jss.2023.111724 | Gradient-based causal structure learning with PageRank; a baseline compared in MHP-RCA |

| 13 | Root Cause Analysis of Failures in Microservices through Causal Discovery | A. Ikram, S. Chakraborty, S. Mitra, S. K. Saini, S. Bagchi, M. Kocaoglu | 2022 | NeurIPS 2022 | Not assigned | Scalable hierarchical and localized causal discovery for root cause detection |

| 14 | Explaining Microservices' Cascading Failures From Their Logs | J. Soldani, S. Forti, L. Roveroni, A. Brogi | 2024 | Software: Practice and Experience | 10.1002/spe.3400 | Explainable, log-based reasoning about cascading failures |

| 15 | Leveraging multi-agent framework for root cause analysis | F. Fu, H. Ding, Y. Qin, J. Yu, D. Xu | 2026 | Complex \& Intelligent Systems, vol. 12, art. 4 | 10.1007/s40747-025-02096-0 | LLM-based multi-agent RCA over logs and metrics; recent contrasting direction |



\---



\# 3. Refined Novelty Statement



Existing microservice root cause analysis work already combines several telemetry sources : Eadro, Nezha and DiagFusion fuse metrics, logs and traces; MULAN fuses metrics and logs; MHP-RCA infers causal graphs from metrics and audit logs. Supervised and explainable ranking also exists: Eadro learns from annotated data, and XTreeAD combines XGBoost, SHAP and the service-call graph on metrics. Work on software changes, such as SCWarn, focuses on detecting whether a change is bad, not on ranking which service is the root cause among services that all show symptoms.



The contribution of this project is narrower: \*\*a controlled, reproducible study of whether software-change evidence improves service-level root-cause ranking.\*\* Six fault types are injected automatically in the OpenTelemetry Demo, harmless decoy changes are added so that a recent change is not automatically the cause, and a labelled dataset with one row per (run, candidate service) is built. Random Forest, XGBoost and XGBRanker are compared with an anomaly-score baseline and a dependency-graph baseline using grouped cross-validation by run ID and Top-1, Top-3 and MRR. Evidence-source ablation measures the contribution of change evidence relative to metrics, logs, traces and dependencies, the decoy runs measure how often a harmless change makes the model blame the wrong service, and SHAP explains each ranking. In the papers reviewed here, none of them measures the contribution of software-change evidence to service-level root-cause ranking in this way.



\---



\# 4. References



\[1] Z. Zhang, J. Wang, B. Li, Y. Liu, H. Wu and P. C. K. Hung, "MHP-RCA: Multivariate Hawkes Process-based Root Cause Analysis in microservice systems," Information and Software Technology, vol. 189, art. 107938, 2026. doi:10.1016/j.infsof.2025.107938



\[2] C. Lee, T. Yang, Z. Chen, Y. Su and M. R. Lyu, "Eadro: An End-to-End Troubleshooting Framework for Microservices on Multi-source Data," in Proc. IEEE/ACM 45th Int. Conf. on Software Engineering (ICSE), 2023, pp. 1750-1762. doi:10.1109/ICSE48619.2023.00150



\[3] G. Yu, P. Chen, Y. Li, H. Chen, X. Li and Z. Zheng, "Nezha: Interpretable Fine-Grained Root Causes Analysis for Microservices on Multi-modal Observability Data," in Proc. ACM ESEC/FSE, 2023, pp. 553-565. doi:10.1145/3611643.3616249



\[4] L. Zheng, Z. Chen, J. He and H. Chen, "MULAN: Multi-modal Causal Structure Learning and Root Cause Analysis for Microservice Systems," in Proc. ACM Web Conference (WWW), 2024, pp. 4107-4116. doi:10.1145/3589334.3645442



\[5] Y. Zhang, Z. Guan, H. Qian, L. Xu, H. Liu, Q. Wen, L. Sun, J. Jiang, L. Fan and M. Ke, "CloudRCA: A Root Cause Analysis Framework for Cloud Computing Platforms," in Proc. ACM CIKM, 2021, pp. 4373-4382. doi:10.1145/3459637.3481903



\[6] S. Zhang et al., "Robust Failure Diagnosis of Microservice System through Multimodal Data," IEEE Trans. Services Computing, vol. 16, no. 6, pp. 3851-3864, 2023. arXiv:2302.10512



\[7] L. Pham et al., "RCAEval: A Benchmark for Root Cause Analysis of Microservice Systems with Telemetry Data," in WWW Companion, 2025. arXiv:2412.17015



\[8] L. Wu, J. Tordsson, E. Elmroth and O. Kao, "MicroRCA: Root Cause Localization of Performance Issues in Microservices," in IEEE/IFIP NOMS, 2020, pp. 1-9. doi:10.1109/NOMS47738.2020.9110353



\[9] N. Fu, G. Cheng, Y. Teng, G. Dai, S. Yu and Z. Chen, "Intelligent Root Cause Localization in MicroService Systems: A Survey and New Perspectives," ACM Computing Surveys, vol. 57, no. 12, art. 325, 2025. doi:10.1145/3736755



\[10] Liatsas et al., "XTreeAD: Explainable Boosting Trees for Anomaly Detection in Cloud-native Services," NFV workshop paper, Zenodo, 21 Oct 2025. https://zenodo.org/records/17404492



\[11] N. Zhao, J. Chen, Z. Yu, H. Wang, J. Li, B. Qiu, H. Xu, W. Zhang, K. Sui and D. Pei, "Identifying Bad Software Changes via Multimodal Anomaly Detection for Online Service Systems," in Proc. ACM ESEC/FSE, 2021, pp. 527-539. doi:10.1145/3468264.3468543



\[12] R. Xin, P. Chen and Z. Zhao, "CausalRCA: Causal inference based precise fine-grained root cause localization for microservice applications," Journal of Systems and Software, vol. 203, art. 111724, 2023. doi:10.1016/j.jss.2023.111724



\[13] A. Ikram, S. Chakraborty, S. Mitra, S. K. Saini, S. Bagchi and M. Kocaoglu, "Root Cause Analysis of Failures in Microservices through Causal Discovery," in NeurIPS, 2022.



\[14] J. Soldani, S. Forti, L. Roveroni and A. Brogi, "Explaining Microservices' Cascading Failures From Their Logs," Software: Practice and Experience, 2024. doi:10.1002/spe.3400



\[15] F. Fu, H. Ding, Y. Qin, J. Yu and D. Xu, "Leveraging multi-agent framework for root cause analysis," Complex \& Intelligent Systems, vol. 12, art. 4, 2026. doi:10.1007/s40747-025-02096-0

