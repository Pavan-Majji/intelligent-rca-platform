import pandas as pd
from sklearn.model_selection import GroupKFold, GroupShuffleSplit


def split_by_run_id(
    df: pd.DataFrame,
    run_col: str = "run_id",
    test_size: float = 0.3,
    random_state: int = 42,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """
    Split DataFrame into train and test sets grouped by run_id.
    All rows belonging to a given run_id stay in either train or test.
    """
    splitter = GroupShuffleSplit(
        n_splits=1,
        test_size=test_size,
        random_state=random_state,
    )
    train_idx, test_idx = next(splitter.split(df, groups=df[run_col]))
    return df.iloc[train_idx].copy(), df.iloc[test_idx].copy()


def get_grouped_kfold_splits(
    df: pd.DataFrame,
    run_col: str = "run_id",
    n_splits: int = 5,
) -> list[tuple[pd.DataFrame, pd.DataFrame]]:
    """
    Generate (train_df, test_df) folds grouped by run_id with no run overlap.
    """
    gkf = GroupKFold(n_splits=n_splits)
    folds: list[tuple[pd.DataFrame, pd.DataFrame]] = []
    for train_idx, test_idx in gkf.split(df, groups=df[run_col]):
        folds.append((df.iloc[train_idx].copy(), df.iloc[test_idx].copy()))
    return folds
