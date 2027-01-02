"""Week 5 ML training, 5-fold GroupKFold evaluation, ablation, and SHAP script."""

from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import GroupKFold

try:
    from xgboost import XGBClassifier, XGBRanker

    HAS_XGB = True
except ImportError:
    HAS_XGB = False

try:
    import shap

    HAS_SHAP = True
except ImportError:
    shap = None
    HAS_SHAP = False


def compute_ranking_metrics(
    eval_df: pd.DataFrame, score_col: str = "score"
) -> tuple[float, float, float]:
    top1, top3, mrr = [], [], []
    for _, grp in eval_df.groupby("run_id"):
        grp = grp.sort_values(
            [score_col, "candidate_service"], ascending=[False, True]
        ).reset_index(drop=True)
        pos_idx = grp.index[grp["label"] == 1].tolist()
        if not pos_idx:
            continue
        rank = pos_idx[0] + 1
        top1.append(1.0 if rank == 1 else 0.0)
        top3.append(1.0 if rank <= 3 else 0.0)
        mrr.append(1.0 / rank)
    return float(np.mean(top1)), float(np.mean(top3)), float(np.mean(mrr))


def build_feature_sets(all_features: list[str]) -> dict[str, list[str]]:
    changes_cols = [c for c in all_features if c.startswith("c_") or c.startswith("rel_c_")]
    dep_cols = [c for c in all_features if c.startswith("dep_")]
    trace_cols = [c for c in all_features if c.startswith("t_") or c.startswith("rel_t_")]
    return {
        "all": all_features,
        "without_changes": [c for c in all_features if c not in changes_cols],
        "without_dependency": [c for c in all_features if c not in dep_cols],
        # Removing traces also removes their derived dependency features (per audit).
        "without_traces": [c for c in all_features if c not in trace_cols and c not in dep_cols],
    }


def main() -> None:
    data_path = Path("data/dataset_v1.csv")
    df = pd.read_csv(data_path)

    meta_cols = ["run_id", "candidate_service", "label", "fault_type"]
    all_features = [c for c in df.columns if c not in meta_cols]
    feature_sets = build_feature_sets(all_features)

    gkf = GroupKFold(n_splits=5)
    groups = df["run_id"]
    y = df["label"].values
    results = []

    no_change_mask = df.groupby("run_id")["c_n_total"].transform("sum") == 0
    no_change_results: list[dict[str, object]] = []

    for fs_name, cols in feature_sets.items():
        x_mat = df[cols].values

        rf_oof = np.zeros(len(df))
        for tr_idx, va_idx in gkf.split(x_mat, y, groups):
            rf = RandomForestClassifier(
                n_estimators=200, random_state=42, class_weight="balanced", n_jobs=-1
            )
            rf.fit(x_mat[tr_idx], y[tr_idx])
            rf_oof[va_idx] = rf.predict_proba(x_mat[va_idx])[:, 1]
        t1, t3, mrr = compute_ranking_metrics(df.assign(score=rf_oof))
        results.append(
            {
                "features": fs_name,
                "model": "RandomForest",
                "n_features": len(cols),
                "Top-1": t1,
                "Top-3": t3,
                "MRR": mrr,
            }
        )
        if fs_name == "all" and no_change_mask.any():
            nt1, nt3, nmrr = compute_ranking_metrics(
                df[no_change_mask].assign(score=rf_oof[no_change_mask])
            )
            no_change_results.append(
                {"model": "RandomForest", "Top-1": nt1, "Top-3": nt3, "MRR": nmrr}
            )

        if HAS_XGB:
            xgb_oof = np.zeros(len(df))
            for tr_idx, va_idx in gkf.split(x_mat, y, groups):
                pos = y[tr_idx].sum()
                spw = (len(tr_idx) - pos) / max(pos, 1)
                clf = XGBClassifier(
                    n_estimators=200,
                    max_depth=4,
                    learning_rate=0.05,
                    scale_pos_weight=spw,
                    random_state=42,
                    eval_metric="logloss",
                    verbosity=0,
                )
                clf.fit(x_mat[tr_idx], y[tr_idx])
                xgb_oof[va_idx] = clf.predict_proba(x_mat[va_idx])[:, 1]
            t1, t3, mrr = compute_ranking_metrics(df.assign(score=xgb_oof))
            results.append(
                {
                    "features": fs_name,
                    "model": "XGBoost",
                    "n_features": len(cols),
                    "Top-1": t1,
                    "Top-3": t3,
                    "MRR": mrr,
                }
            )
            if fs_name == "all" and no_change_mask.any():
                nt1, nt3, nmrr = compute_ranking_metrics(
                    df[no_change_mask].assign(score=xgb_oof[no_change_mask])
                )
                no_change_results.append(
                    {"model": "XGBoost", "Top-1": nt1, "Top-3": nt3, "MRR": nmrr}
                )

            rank_oof = np.zeros(len(df))
            for tr_idx, va_idx in gkf.split(x_mat, y, groups):
                tr_df = df.iloc[tr_idx].sort_values("run_id")
                tr_groups = tr_df.groupby("run_id", sort=False).size().tolist()
                ranker = XGBRanker(
                    n_estimators=200,
                    max_depth=4,
                    learning_rate=0.05,
                    objective="rank:pairwise",
                    random_state=42,
                    verbosity=0,
                )
                ranker.fit(tr_df[cols].values, tr_df["label"].values, group=tr_groups)
                rank_oof[va_idx] = ranker.predict(x_mat[va_idx])
            t1, t3, mrr = compute_ranking_metrics(df.assign(score=rank_oof))
            results.append(
                {
                    "features": fs_name,
                    "model": "XGBRanker",
                    "n_features": len(cols),
                    "Top-1": t1,
                    "Top-3": t3,
                    "MRR": mrr,
                }
            )
            if fs_name == "all" and no_change_mask.any():
                nt1, nt3, nmrr = compute_ranking_metrics(
                    df[no_change_mask].assign(score=rank_oof[no_change_mask])
                )
                no_change_results.append(
                    {"model": "XGBRanker", "Top-1": nt1, "Top-3": nt3, "MRR": nmrr}
                )

    res_df = pd.DataFrame(results)
    print(res_df.to_string(index=False, float_format=lambda x: f"{x:.4f}"))

    rf_full = RandomForestClassifier(
        n_estimators=200, random_state=42, class_weight="balanced", n_jobs=-1
    )
    rf_full.fit(df[all_features].values, y)
    imp = (
        pd.Series(rf_full.feature_importances_, index=all_features)
        .sort_values(ascending=False)
        .head(15)
    )

    out_lines = [
        "# Week 5 ML Evaluation & Ablation Results",
        "",
        f"- Dataset: `data/dataset_v1.csv` ({len(df)} rows, "
        f"{df['run_id'].nunique()} runs, {len(all_features)} features)",
        "- Split: 5-fold `GroupKFold` grouped by `run_id`",
        f"- XGBoost available: `{HAS_XGB}` | SHAP available: `{HAS_SHAP}`",
        "",
        "## Model & Ablation Results",
        "",
        "| Features | Model | # Features | Top-1 | Top-3 | MRR |",
        "|---|---|---:|---:|---:|---:|",
    ]
    for _, row in res_df.iterrows():
        out_lines.append(
            f"| `{row['features']}` | {row['model']} | {int(row['n_features'])} | "
            f"{row['Top-1']:.4f} | {row['Top-3']:.4f} | {row['MRR']:.4f} |"
        )

    if no_change_results:
        n_no_change_runs = int(df.loc[no_change_mask, "run_id"].nunique())
        out_lines += [
            "",
            f"## No-Change Runs Only ({n_no_change_runs} runs, `all` features)",
            "",
            "| Model | Top-1 | Top-3 | MRR |",
            "|---|---:|---:|---:|",
        ]
        for row in no_change_results:
            out_lines.append(
                f"| {row['model']} | {row['Top-1']:.4f} | {row['Top-3']:.4f} | {row['MRR']:.4f} |"
            )

    out_lines += [
        "",
        "## Top 15 Important Features (RandomForest)",
        "",
        "| Feature | Importance |",
        "|---|---:|",
    ]
    for feat, val in imp.items():
        out_lines.append(f"| `{feat}` | {val:.4f} |")

    if HAS_SHAP:
        try:
            import shap

            sample_n = min(500, len(df))
            x_sample = df[all_features].sample(n=sample_n, random_state=42)
            explainer = shap.TreeExplainer(rf_full)
            shap_vals = explainer.shap_values(x_sample)
            if isinstance(shap_vals, list):
                sv = shap_vals[1] if len(shap_vals) > 1 else shap_vals[0]
            elif getattr(shap_vals, "ndim", 0) == 3:
                sv = shap_vals[:, :, 1]
            else:
                sv = shap_vals
            mean_abs = np.abs(sv).mean(axis=0)
            shap_imp = pd.Series(mean_abs, index=all_features).sort_values(ascending=False).head(15)
            out_lines += [
                "",
                "## Top 15 SHAP Features (RandomForest, Mean |SHAP|)",
                "",
                "| Feature | Mean |SHAP| |",
                "|---|---:|",
            ]
            for feat, val in shap_imp.items():
                out_lines.append(f"| `{feat}` | {val:.4f} |")
        except Exception as exc:
            out_lines += [
                "",
                "## SHAP Explainability",
                "",
                f"- Skipped due to runtime error: `{exc}`",
            ]

    Path("docs/week5_ml_results.md").write_text("\n".join(out_lines) + "\n", encoding="utf-8")
    print("\nSaved docs/week5_ml_results.md")


if __name__ == "__main__":
    main()
