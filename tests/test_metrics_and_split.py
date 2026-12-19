import pandas as pd
import pytest

from backend.app.ml.metrics import compute_ranking_metrics
from backend.app.ml.split import get_grouped_kfold_splits, split_by_run_id


def make_dummy_dataset() -> pd.DataFrame:
    """Small made-up dataset with fault runs and one normal (no-fault) run."""
    rows = [
        # run_1: true root cause 'cart' is rank 1 (score 0.95)
        {"run_id": "run_1", "service": "cart", "score": 0.95, "label": 1},
        {"run_id": "run_1", "service": "checkout", "score": 0.70, "label": 0},
        {"run_id": "run_1", "service": "payment", "score": 0.40, "label": 0},
        # run_2: true root cause 'payment' is rank 2 (score 0.60 behind 0.85)
        {"run_id": "run_2", "service": "frontend", "score": 0.85, "label": 0},
        {"run_id": "run_2", "service": "payment", "score": 0.60, "label": 1},
        {"run_id": "run_2", "service": "shipping", "score": 0.30, "label": 0},
        # run_3: true root cause 'shipping' is rank 4 (outside Top-3)
        {"run_id": "run_3", "service": "cart", "score": 0.90, "label": 0},
        {"run_id": "run_3", "service": "checkout", "score": 0.80, "label": 0},
        {"run_id": "run_3", "service": "payment", "score": 0.50, "label": 0},
        {"run_id": "run_3", "service": "shipping", "score": 0.20, "label": 1},
        # run_4: normal run (no fault, all labels 0 -> should be excluded from metrics)
        {"run_id": "run_4", "service": "cart", "score": 0.10, "label": 0},
        {"run_id": "run_4", "service": "payment", "score": 0.05, "label": 0},
    ]
    return pd.DataFrame(rows)


def test_ranking_metrics_on_made_up_dataset():
    df = make_dummy_dataset()
    metrics = compute_ranking_metrics(df)

    # 3 fault runs (run_1, run_2, run_3); run_4 excluded
    # Top-1: only run_1 has true cause at rank 1 -> 1/3
    # Top-3: run_1 (rank 1) and run_2 (rank 2) -> 2/3
    # MRR: (1/1 + 1/2 + 1/4) / 3 = 1.75 / 3
    assert metrics["num_fault_runs"] == 3
    assert metrics["top1"] == pytest.approx(1.0 / 3.0)
    assert metrics["top3"] == pytest.approx(2.0 / 3.0)
    assert metrics["mrr"] == pytest.approx(1.75 / 3.0)


def test_grouped_split_no_run_overlap():
    df = make_dummy_dataset()
    train_df, test_df = split_by_run_id(df, test_size=0.25, random_state=42)

    train_runs = set(train_df["run_id"])
    test_runs = set(test_df["run_id"])

    assert len(train_runs) > 0
    assert len(test_runs) > 0
    assert train_runs.isdisjoint(test_runs)


def test_grouped_kfold_no_run_overlap():
    df = make_dummy_dataset()
    folds = get_grouped_kfold_splits(df, n_splits=4)

    assert len(folds) == 4
    for train_df, test_df in folds:
        train_runs = set(train_df["run_id"])
        test_runs = set(test_df["run_id"])
        assert train_runs.isdisjoint(test_runs)