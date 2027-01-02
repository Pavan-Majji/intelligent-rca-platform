"""End-to-end campaign export and data integrity tests."""

import json
from pathlib import Path

import pandas as pd
import pytest

from app.telemetry.build_features import META, assemble, build_campaign, build_run
from app.telemetry.run_loader import load_run
from tests.run_helpers import END, SERVICES, START, make_run


def test_campaign_retry_and_schema(tmp_path: Path) -> None:
    runs = tmp_path / "runs"
    folder = make_run(runs)
    make_run(runs, "R0002")
    roster = tmp_path / "services.csv"
    pd.DataFrame({"service": [*SERVICES, "valkey-cart"]}).to_csv(roster, index=False)
    header = "run_id,fault_type,target_service,window_start,window_end,status\n"
    record = f"api_timeout,cart,{START.isoformat()},{END.isoformat()},"
    (runs / "run_log.csv").write_text(
        header + f"R0001,{record}failed\nR0001,{record}ok\nR0002,{record}failed\n", encoding="utf-8"
    )
    output = tmp_path / "data"
    data = build_campaign(runs, output, roster, expected=1)
    assert data.run_id.unique().tolist() == [folder.run_id]
    assert len(data) == len(SERVICES) + 1
    assert data.loc[data.label == 1, "candidate_service"].tolist() == ["cart"]
    assert data[data.candidate_service == "valkey-cart"].m_base_samples.item() == 0
    assert (output / "dataset_v1.csv").is_file()
    assert len(pd.read_csv(output / "audit_report.csv")) == 1
    schema = json.loads((output / "dataset_v1_columns.json").read_text(encoding="utf-8"))
    cols = set().union(*schema["feature_groups"].values())
    assert cols == set(data) - set(META)
    assert "rel_c_n_recent_rank" in schema["ablation_sets_drop_these"]["without_changes"]
    assert "dep_in_degree" in schema["ablation_sets_drop_these"]["without_traces"]
    with pytest.raises(ValueError, match="Incomplete"):
        build_campaign(runs, output, roster, expected=2)


def test_change_and_trace_boundaries(tmp_path: Path) -> None:
    folder = make_run(tmp_path)
    run = load_run(folder.root)
    anchor = pd.Timestamp(START) + pd.Timedelta(seconds=300)
    run.changes.loc[0, "time"] = anchor + pd.Timedelta(seconds=30)
    run.spans.loc[run.spans.service == "cart", "start_time"] = anchor
    run.logs.loc[run.logs.service == "payment", "time"] = anchor
    frame, audit = build_run(run, SERVICES)
    assert audit["changes"] == 1
    rows = frame.set_index("candidate_service")
    assert rows.loc["cart", "c_has_recent"] == 1
    assert rows.loc["cart", "t_err_origin_inc"] == 1
    assert rows.loc["cart", "t_first_err_rel"] == 0
    assert rows.loc["checkout", "dep_n_erroring_callees"] == 1
    assert rows.loc["payment", "l_warn_inc"] == 1
    run.changes.loc[0, "time"] = anchor + pd.Timedelta(seconds=31)
    after, _ = build_run(run, SERVICES)
    assert after.c_n_recent.sum() == 0
    assert after.c_n_total.sum() == 1


def test_label_isolation_and_duplicates(tmp_path: Path) -> None:
    run = load_run(make_run(tmp_path).root)
    first, _ = build_run(run, SERVICES)
    run.label["is_decoy_present"] = True
    run.label["root_cause_service"] = "ad"
    with pytest.raises(ValueError, match="disagree"):
        build_run(run, SERVICES)
    run.meta.target_service = "ad"
    other, _ = build_run(run, SERVICES)
    pd.testing.assert_frame_equal(first.drop(columns=META), other.drop(columns=META))
    with pytest.raises(ValueError, match="Duplicate"):
        assemble([first, other])


def test_duplicate_metric_rejected(tmp_path: Path) -> None:
    run = load_run(make_run(tmp_path).root)
    run.metrics.loc[len(run.metrics)] = run.metrics.iloc[0]
    with pytest.raises(ValueError, match="duplicate"):
        build_run(run, SERVICES)
