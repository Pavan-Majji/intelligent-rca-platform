import pandas as pd


def compute_ranking_metrics(
    df: pd.DataFrame,
    run_col: str = "run_id",
    score_col: str = "score",
    label_col: str = "label",
) -> dict[str, float]:
    """
    Compute Top-1, Top-3, and MRR over fault runs only.
    Normal runs (where label sum == 0) are excluded.
    """
    top1_hits = 0
    top3_hits = 0
    reciprocal_ranks = []

    for _, group in df.groupby(run_col):
        # Skip normal runs with no true root cause
        if group[label_col].sum() == 0:
            continue

        # Sort candidate services from highest score to lowest
        ranked = group.sort_values(by=score_col, ascending=False).reset_index(drop=True)

        # Find 1-based rank positions where label == 1
        positive_positions = ranked.index[ranked[label_col] == 1].tolist()
        best_rank = positive_positions[0] + 1

        if best_rank == 1:
            top1_hits += 1
        if best_rank <= 3:
            top3_hits += 1
        reciprocal_ranks.append(1.0 / best_rank)

    n_fault_runs = len(reciprocal_ranks)
    if n_fault_runs == 0:
        return {"top1": 0.0, "top3": 0.0, "mrr": 0.0, "num_fault_runs": 0}

    return {
        "top1": top1_hits / n_fault_runs,
        "top3": top3_hits / n_fault_runs,
        "mrr": sum(reciprocal_ranks) / n_fault_runs,
        "num_fault_runs": n_fault_runs,
    }
