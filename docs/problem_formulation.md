# Problem formulation (Ananya, Week 1)

Formal Problem Statement

How can we automatically identify, rank, and explain the service responsible for a failure in a microservice application when multiple connected services exhibit abnormal behavior simultaneously?



\## ML Formulation (5 Key Points)

1\. \*\*Sample:\*\* One sample = one `(run\_id, candidate\_service)` pair.

2\. \*\*Label:\*\* `1` if the service is the injected root cause, else `0`.

3\. \*\*Ranking:\*\* Sort the model scores of all candidate services within a run from highest to lowest to produce Top-3 predictions.

4\. \*\*Split:\*\* Grouped split by `run\_id` (\~70/30 or 5-fold `GroupKFold`) so no run appears in both train and test sets.

5\. \*\*Evaluation:\*\* Evaluated using Top-1, Top-3, and MRR (excluding normal runs), compared against two baselines (anomaly-score and dependency-graph).



Status: \[x] drafted \[x] presented \[ ] approved by guide

