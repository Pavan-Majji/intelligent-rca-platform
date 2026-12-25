import pandas as pd

from backend.app.ml.ranker import predict_rankings, train_xgbranker
from backend.app.ml.report import build_results_table


def _sample_runs_df() -> pd.DataFrame:
    rows = []
    for run_id in ("run_1", "run_2", "run_3", "run_4"):
        rows.extend(
            [
                {"run_id": run_id, "service": "auth", "f1": 0.9, "f2": 1.0, "label": 1},
                {"run_id": run_id, "service": "cart", "f1": 0.2, "f2": 0.1, "label": 0},
                {"run_id": run_id, "service": "pay", "f1": 0.1, "f2": 0.0, "label": 0},
            ]
        )
    return pd.DataFrame(rows)


def test_xgbranker_train_and_predict_ranks():
    df = _sample_runs_df()
    features = ["f1", "f2"]

    model = train_xgbranker(df, features, random_state=42)
    preds = predict_rankings(model, df, features)

    assert set(preds["run_id"]) == {"run_1", "run_2", "run_3", "run_4"}
    assert set(preds["rank"]) == {1, 2, 3}
    top1_services = preds[preds["rank"] == 1]["service"].tolist()
    assert all(svc == "auth" for svc in top1_services)


def test_build_results_table_summary():
    df = _sample_runs_df()
    features = ["f1", "f2"]
    model = train_xgbranker(df, features, random_state=42)
    preds = predict_rankings(model, df, features)

    table = build_results_table([("xgbranker", preds), ("xgbranker", preds)])

    assert len(table) == 1
    assert table.loc[0, "model"] == "xgbranker"
    assert table.loc[0, "num_folds"] == 2
    assert "top1_formatted" in table.columns
    assert "mrr_formatted" in table.columns
