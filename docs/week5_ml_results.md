# Week 5 ML Evaluation & Ablation Results

- Dataset: `data/dataset_v1.csv` (3600 rows, 240 runs, 59 features)
- Split: 5-fold `GroupKFold` grouped by `run_id`
- XGBoost available: `True` | SHAP available: `False`

## Model & Ablation Results

| Features | Model | # Features | Top-1 | Top-3 | MRR |
|---|---|---:|---:|---:|---:|
| `all` | RandomForest | 59 | 0.7542 | 0.8667 | 0.8319 |
| `all` | XGBoost | 59 | 0.7583 | 0.8750 | 0.8319 |
| `all` | XGBRanker | 59 | 0.7375 | 0.8667 | 0.8178 |
| `without_changes` | RandomForest | 49 | 0.6500 | 0.7917 | 0.7489 |
| `without_changes` | XGBoost | 49 | 0.6458 | 0.8167 | 0.7529 |
| `without_changes` | XGBRanker | 49 | 0.6333 | 0.8042 | 0.7391 |
| `without_dependency` | RandomForest | 53 | 0.7458 | 0.8500 | 0.8231 |
| `without_dependency` | XGBoost | 53 | 0.7542 | 0.8708 | 0.8269 |
| `without_dependency` | XGBRanker | 53 | 0.7333 | 0.8583 | 0.8111 |
| `without_traces` | RandomForest | 41 | 0.7583 | 0.8583 | 0.8302 |
| `without_traces` | XGBoost | 41 | 0.7458 | 0.8667 | 0.8186 |
| `without_traces` | XGBRanker | 41 | 0.7083 | 0.8583 | 0.7967 |

## Top 15 Important Features (RandomForest)

| Feature | Importance |
|---|---:|
| `rel_c_n_recent_rank` | 0.0656 |
| `t_dur_ratio` | 0.0428 |
| `c_run_n_recent` | 0.0385 |
| `m_inc_samples` | 0.0383 |
| `rel_t_dur_ratio_ratio_to_max` | 0.0378 |
| `l_first_err_rel` | 0.0377 |
| `t_first_err_rel` | 0.0350 |
| `m_latency_p50_ms_z` | 0.0335 |
| `c_n_total` | 0.0330 |
| `rel_t_dur_ratio_rank` | 0.0313 |
| `rel_l_err_ratio_ratio_to_max` | 0.0307 |
| `t_span_rate_ratio` | 0.0275 |
| `c_min_gap_s` | 0.0271 |
| `l_err_rate_per_min` | 0.0266 |
| `l_n_lines` | 0.0259 |
