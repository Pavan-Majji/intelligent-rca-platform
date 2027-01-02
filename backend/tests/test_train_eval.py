"""Unit tests for Week 5 ML evaluation and ablation helpers."""

import pandas as pd

from app.ml.train_eval import build_feature_sets, compute_ranking_metrics


def test_compute_ranking_metrics_tie_breaks_by_service_name() -> None:
    df = pd.DataFrame(
        [
            {"run_id": "R0001", "candidate_service": "cart", "label": 1, "score": 0.5},
            {"run_id": "R0001", "candidate_service": "ad", "label": 0, "score": 0.5},
            {"run_id": "R0001", "candidate_service": "payment", "label": 0, "score": 0.2},
        ]
    )
    top1, top3, mrr = compute_ranking_metrics(df)
    assert top1 == 0.0
    assert top3 == 1.0
    assert mrr == 0.5


def test_build_feature_sets_without_traces_excludes_dependencies() -> None:
    cols = ["m_cpu", "t_dur_ratio", "rel_t_dur_rank", "dep_callers", "c_n_total", "rel_c_rank"]
    fs = build_feature_sets(cols)
    assert fs["without_traces"] == ["m_cpu", "c_n_total", "rel_c_rank"]
    assert fs["without_changes"] == ["m_cpu", "t_dur_ratio", "rel_t_dur_rank", "dep_callers"]
    assert fs["without_dependency"] == [
        "m_cpu",
        "t_dur_ratio",
        "rel_t_dur_rank",
        "c_n_total",
        "rel_c_rank",
    ]
