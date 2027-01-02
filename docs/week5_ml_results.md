# Week 5 ML Evaluation & Ablation Results

- Dataset: `data/dataset_v1.csv` (3600 rows, 240 runs, 59 features)
- Split: 5-fold `GroupKFold` grouped by `run_id`
- XGBoost available: `True` | SHAP available: `True`

## Model & Ablation Results

| Features | Model | # Features | Top-1 | Top-3 | MRR |
|---|---|---:|---:|---:|---:|
| `all` | RandomForest | 59 | 0.7542 | 0.8542 | 0.8306 |
| `all` | XGBoost | 59 | 0.7583 | 0.8542 | 0.8274 |
| `all` | XGBRanker | 59 | 0.7417 | 0.8500 | 0.8170 |
| `without_changes` | RandomForest | 49 | 0.6542 | 0.7833 | 0.7554 |
| `without_changes` | XGBoost | 49 | 0.6375 | 0.8000 | 0.7473 |
| `without_changes` | XGBRanker | 49 | 0.6333 | 0.7833 | 0.7351 |
| `without_dependency` | RandomForest | 53 | 0.7458 | 0.8417 | 0.8225 |
| `without_dependency` | XGBoost | 53 | 0.7417 | 0.8542 | 0.8200 |
| `without_dependency` | XGBRanker | 53 | 0.7417 | 0.8458 | 0.8133 |
| `without_traces` | RandomForest | 35 | 0.7417 | 0.8375 | 0.8169 |
| `without_traces` | XGBoost | 35 | 0.7292 | 0.8250 | 0.8031 |
| `without_traces` | XGBRanker | 35 | 0.7333 | 0.8458 | 0.8084 |

## No-Change Runs Only (168 runs, `all` features)

| Model | Top-1 | Top-3 | MRR |
|---|---:|---:|---:|
| RandomForest | 0.6488 | 0.7917 | 0.7581 |
| XGBoost | 0.6607 | 0.7917 | 0.7564 |
| XGBRanker | 0.6310 | 0.7857 | 0.7386 |

## Top 15 Important Features (RandomForest)

| Feature | Importance |
|---|---:|
| `rel_c_n_recent_rank` | 0.0660 |
| `t_dur_ratio` | 0.0429 |
| `m_inc_samples` | 0.0383 |
| `c_run_n_recent` | 0.0383 |
| `l_first_err_rel` | 0.0379 |
| `rel_t_dur_ratio_ratio_to_max` | 0.0378 |
| `t_first_err_rel` | 0.0352 |
| `c_n_total` | 0.0330 |
| `m_latency_p50_ms_z` | 0.0329 |
| `rel_t_dur_ratio_rank` | 0.0318 |
| `rel_l_err_ratio_ratio_to_max` | 0.0306 |
| `t_span_rate_ratio` | 0.0276 |
| `c_min_gap_s` | 0.0271 |
| `l_err_rate_per_min` | 0.0266 |
| `l_n_lines` | 0.0262 |

## Top 15 SHAP Features (RandomForest, Mean |SHAP|)

| Feature | Mean |SHAP| |
|---|---:|
| `rel_c_n_recent_rank` | 0.0363 |
| `c_run_n_recent` | 0.0252 |
| `m_inc_samples` | 0.0245 |
| `c_n_total` | 0.0226 |
| `t_n_spans_inc` | 0.0224 |
| `t_dur_ratio` | 0.0220 |
| `l_err_rate_per_min` | 0.0191 |
| `c_min_gap_s` | 0.0189 |
| `rel_t_dur_ratio_ratio_to_max` | 0.0187 |
| `l_err_inc` | 0.0180 |
| `m_latency_p50_ms_z` | 0.0166 |
| `c_has_recent` | 0.0162 |
| `l_first_err_rel` | 0.0159 |
| `t_first_err_rel` | 0.0152 |
| `t_span_rate_ratio` | 0.0151 |
