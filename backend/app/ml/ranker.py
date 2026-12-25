import numpy as np
import pandas as pd
from xgboost import XGBRanker


def _prepare_grouped_data(df: pd.DataFrame, feature_cols: list[str], group_col: str = "run_id"):
    ordered = df.sort_values(group_col, kind="mergesort").reset_index(drop=True)
    x = ordered[feature_cols].to_numpy(dtype=float)
    y = ordered["label"].to_numpy(dtype=float) if "label" in ordered.columns else None
    groups = ordered.groupby(group_col, sort=False).size().to_numpy(dtype=int)
    return ordered, x, y, groups


def train_xgbranker(
    train_df: pd.DataFrame,
    feature_cols: list[str],
    group_col: str = "run_id",
    random_state: int = 42,
) -> XGBRanker:
    """Train an XGBRanker model using run_id as query groups."""
    _, x_train, y_train, groups_train = _prepare_grouped_data(train_df, feature_cols, group_col)

    model = XGBRanker(
        objective="rank:pairwise",
        n_estimators=50,
        learning_rate=0.1,
        max_depth=3,
        random_state=random_state,
        n_jobs=1,
    )
    model.fit(x_train, y_train, group=groups_train)
    return model


def predict_rankings(
    model: XGBRanker,
    df: pd.DataFrame,
    feature_cols: list[str],
    group_col: str = "run_id",
    service_col: str = "service",
) -> pd.DataFrame:
    """Score services per run_id and attach 1-based rank (1 = highest score)."""
    ordered, x, _, _ = _prepare_grouped_data(df, feature_cols, group_col)
    scores = model.predict(x)

    result = ordered[[c for c in [group_col, service_col, "label"] if c in ordered.columns]].copy()
    result["score"] = np.asarray(scores, dtype=float)
    result = result.sort_values([group_col, "score"], ascending=[True, False]).reset_index(
        drop=True
    )
    result["rank"] = result.groupby(group_col).cumcount() + 1
    return result
