import numpy as np
import pandas as pd
from backend.app.ml.metrics import compute_ranking_metrics


def build_results_table(fold_predictions: list[tuple[str, pd.DataFrame]]) -> pd.DataFrame:
    """Build mean +/- spread summary table across CV folds for each model."""
    rows_by_model: dict[str, list[dict[str, float]]] = {}

    for model_name, pred_df in fold_predictions:
        metrics = compute_ranking_metrics(pred_df)
        rows_by_model.setdefault(model_name, []).append(metrics)

    summary_rows = []
    for model_name, metric_list in rows_by_model.items():
        row = {"model": model_name, "num_folds": len(metric_list)}
        for key in ("top1", "top3", "mrr"):
            vals = np.array([m[key] for m in metric_list], dtype=float)
            mean_val = float(np.mean(vals))
            std_val = float(np.std(vals))
            row[f"{key}_mean"] = mean_val
            row[f"{key}_std"] = std_val
            row[f"{key}_formatted"] = f"{mean_val:.3f} +/- {std_val:.3f}"
        summary_rows.append(row)

    return pd.DataFrame(summary_rows)
