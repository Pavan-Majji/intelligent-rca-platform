# Week 5 telemetry audit and feature handoff

**Campaign R0001–R0240 · 15 candidate services · 3,600 rows · 59 features**

All 240 final attempts have status `ok`. The log contains 241 attempts because R0009
succeeded on retry. Only its final attempt contributes rows. Each run has 15 unique
`(run_id, candidate_service)` pairs and exactly one positive label verified against
the injected target. The finished matrix contains 240 positives and 3,360 negatives,
with no duplicate pairs, missing cells or infinite values.

## Evidence coverage

| Source | Included records | Candidate services per run | Check |
| --- | ---: | ---: | --- |
| Prometheus metrics | 100,113 | 7–12 | No duplicate service, metric and timestamp keys |
| Jaeger spans | 1,744,433 | 6–12 | Deduplicated by trace and span ID, filtered to the window and roster |
| Docker log lines | 2,114,647 | 2–12 | All lines have readable timestamps |
| Trace dependencies | 1,708 directed edges across runs | 4–15 edges per run | Parent and child IDs matched within the same trace |
| Software changes | 72 | 0–1 | 36 configuration changes and 36 deployments |

The lightweight deployment uses [services.csv](services.csv). All 15 candidates
remain eligible even when a service produces no records. The builder excludes
`flagd`, `flagd-ui`, `frontend-web`, `load-generator` and `telemetry-docs`.
Across all services, 24,732 spans start outside the recorded whole-second windows.
The local audit counts exclusions only once when multiple filters apply.

### Limits on interpretation

- **Change evidence has no negative examples among changed services.** All 72
  changes identify the labelled service. No decoys were recorded. Compare models
  with and without change features and report the 168 runs without changes
  separately. This campaign cannot measure robustness to harmless changes.
- **Missing signals are common.** In 35 runs fewer than five services wrote log
  lines. In 43 runs the labelled service has no incident metric samples, no
  incident spans and no log lines anywhere in the window. These include all 19
  faults labelled `valkey-cart`. Zero-filled features can indicate missing evidence.
- **Timing is approximate.** The label files provide no injection timestamp.
  The split is 300 seconds after the UTC window start, matching the runner's
  scheduled baseline. In 22 runs either side has fewer than five distinct
  metric timestamps. Eleven windows exceed 615 seconds. The change in R0220
  falls outside the recency interval and contributes only to the total count.
  These findings are warnings. All 240 successful final attempts are retained.

## Rebuild

From `backend/` with its dependencies installed and the campaign folders under
`runs/` at the repository root, run

```sh
python -m app.telemetry.build_features --expected 240
```

The default uses one worker. Use `--workers 2` for parallel processing if memory
permits. The command writes `dataset_v1.csv`, `audit_report.csv` and
`dataset_v1_columns.json` under the ignored `data/` directory. Runs and datasets
belong on the team drive. The audit CSV contains counts per run, coverage,
excluded sources and elapsed window length. The [column manifest](dataset_v1_columns.json)
lists model inputs and ablation sets.

## Model handoff

Use only columns in `feature_groups`. Keep `run_id` for grouped splits,
`candidate_service` for displaying rankings, `label` for supervision and
`fault_type` for evaluation breakdowns. The ranker accepts
`service_col="candidate_service"`. Use the same grouped folds in every comparison.

| Group | Count | Definition |
| --- | ---: | --- |
| Metrics | 14 | Sample counts, missing-incident flag, normalized mean changes, anomaly summaries and relative values |
| Traces | 18 | Span counts, error rates, error origins, timing, duration and within-run ranks |
| Logs | 11 | Line totals, incident errors and warnings, rate changes, first error and relative values |
| Dependencies | 6 | Counts of callers, callees, reachable neighbours and neighbours above 5% span errors |
| Changes | 10 | Counts by type, time gap in seconds, recent share and within-run position |

Metric deviations use the difference in means divided by the largest of baseline
sample standard deviation, 5% of the absolute baseline mean and 0.000001. Scores
are clipped to ±50. Absolute scores above 3 count as anomalous. Individual
metric columns below 50% coverage are omitted after computing aggregates.
This drops the individual error-rate score in v1. The coverage rule is descriptive
for this campaign. For a new held-out study, select columns on training runs only.

Trace duration is in milliseconds. Error origins are failing spans without
an observed failing child. Docker severity uses explicit level words first and
error keywords as a fallback. Log rates use events per minute. Missing first
errors use the length of the observed incident interval. Change recency spans
600 seconds before through 30 seconds after the scheduled split, within the run.
Relative ranks use average percentile ranks for ties. Larger ranks indicate
more suspicious candidates. Removing traces also removes their derived dependencies.

## Reproducibility

The team-drive export was reproduced byte for byte on Python 3.12 with pandas
2.2.3 and NumPy 2.3.5. Its SHA-256 is
`7ff9c9bca28107415ce632354eadff2ee1fa0afa33ecc839aac89e75a5b9575e`.

The backend environment with pandas 3.1.2 and NumPy 2.6.0 produced the same
keys, labels, column manifest and audit counts. Floating-point differences
affected 22 maximum-deviation ranks and 12 mean-deviation ranks around ties.
Remaining numeric differences were below 0.000001 in absolute value. Use the
same exported CSV across models and folds. Record the digest for each experiment.
