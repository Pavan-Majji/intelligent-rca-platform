"""Tests for the run loader: real file formats in, pandas tables out."""

import json
from pathlib import Path

import pandas as pd
import pytest

from app.runner.run_folder import RunFolder
from app.telemetry.run_loader import (
    CHANGE_COLUMNS,
    LOG_COLUMNS,
    SPAN_COLUMNS,
    RunLoadError,
    list_run_ids,
    load_run,
    read_spans,
)
from tests.run_helpers import (
    default_trace_entries,
    make_run,
    otlp_group,
    write_traces,
)


def is_utc(series: pd.Series) -> bool:
    return isinstance(series.dtype, pd.DatetimeTZDtype) and str(series.dt.tz) == "UTC"


@pytest.fixture
def run(tmp_path: Path):
    folder = make_run(tmp_path)
    return folder, load_run(folder.root)


def test_metrics_table(run) -> None:
    _, loaded = run
    assert list(loaded.metrics.columns) == ["time", "service", "metric", "value"]
    assert len(loaded.metrics) == 6 * 12 * 2
    assert loaded.metrics["value"].dtype == "float64"
    assert is_utc(loaded.metrics["time"])


def test_spans_table_merges_all_service_groups_of_a_trace(run) -> None:
    _, loaded = run
    spans = loaded.spans
    assert list(spans.columns) == list(SPAN_COLUMNS)
    assert len(spans) == 8  # every service's spans, not one entry per trace
    assert set(spans["service"]) >= {"frontend-proxy", "cart", "payment", "ad"}
    assert is_utc(spans["start_time"])
    assert spans["parent_span_id"].isna().sum() == 2  # the two root spans
    assert spans["is_error"].sum() == 1
    assert spans["is_error"].dtype == bool
    assert spans["duration_ms"].eq(12.0).all()


def test_duplicate_span_entries_are_dropped(tmp_path: Path) -> None:
    folder = make_run(tmp_path)
    write_traces(folder, default_trace_entries() * 2)
    assert len(load_run(folder.root).spans) == 8


def test_jaeger_v1_trace_shape_is_supported(tmp_path: Path) -> None:
    v1_trace = {
        "traceID": "t1",
        "spans": [
            {"traceID": "t1", "spanID": "s1", "operationName": "root", "references": [],
             "startTime": 1_000_000, "duration": 4000, "tags": [], "processID": "p1"},
            {"traceID": "t1", "spanID": "s2", "operationName": "child",
             "references": [{"refType": "CHILD_OF", "spanID": "s1"}],
             "startTime": 1_001_000, "duration": 1500,
             "tags": [{"key": "error", "value": True}], "processID": "p2"},
        ],
        "processes": {"p1": {"serviceName": "frontend"}, "p2": {"serviceName": "cart"}},
    }  # fmt: skip
    path = tmp_path / "traces.json"
    path.write_text(json.dumps({"traces": [v1_trace]}), encoding="utf-8")
    spans = read_spans(path)
    assert spans["service"].tolist() == ["frontend", "cart"]
    assert spans["parent_span_id"].isna().tolist() == [True, False]
    assert spans["parent_span_id"].iloc[1] == "s1"
    assert spans["duration_ms"].tolist() == [4.0, 1.5]
    assert spans["is_error"].tolist() == [False, True]


def test_logs_table_from_opensearch_and_docker_files(run) -> None:
    _, loaded = run
    logs = loaded.logs
    assert list(logs.columns) == list(LOG_COLUMNS)
    assert len(logs) == 7
    assert set(logs["source"]) == {"opensearch", "docker"}
    assert is_utc(logs["time"])
    by_message = dict(zip(logs["message"], logs["level"], strict=True))
    assert by_message["boom"] == "ERROR"  # severityText "Error"
    assert by_message["order placed"] == "INFO"
    assert by_message["WARNING: slow ad"] == "WARN"  # level read from the message
    assert by_message["GET /cart ERROR upstream reset"] == "ERROR"
    assert by_message["plain line"] == "UNKNOWN"
    assert set(logs["service"]) == {"cart", "ad", "checkout", "frontend", "payment"}


def test_changes_table_uses_time_column(run) -> None:
    _, loaded = run
    assert list(loaded.changes.columns) == list(CHANGE_COLUMNS)
    assert is_utc(loaded.changes["time"])
    assert loaded.changes.loc[0, "new_version"] == "v2"


def test_meta_and_label_are_kept_out_of_the_tables(run) -> None:
    _, loaded = run
    assert loaded.run_id == "R0001"
    assert loaded.meta.target_service == "cart"
    assert loaded.label == {"root_cause_service": "cart"}
    for table in (loaded.metrics, loaded.spans, loaded.logs, loaded.changes):
        assert not {"label", "fault_type", "target_service"} & set(table.columns)


def test_incomplete_run_is_rejected_with_file_names(tmp_path: Path) -> None:
    folder = make_run(tmp_path)
    folder.metrics_path.write_text("", encoding="utf-8")
    with pytest.raises(RunLoadError, match=r"metrics\.csv"):
        load_run(folder.root)


@pytest.mark.parametrize(
    ("filename", "content", "match"),
    [
        ("traces.json", "{not json", r"traces\.json"),
        ("traces.json", '{"traces": [{"unknown": 1}]}', "no readable spans"),
        ("metrics.csv", "a,b\n1,2\n", "columns"),
        (
            "metrics.csv",
            "time,service,metric,value\n2026-12-23T10:21:00Z,cart,x,abc\n",
            "non-numeric",
        ),
        ("metrics.csv", "time,service,metric,value\nnot-a-time,cart,x,1\n", "unreadable 'time'"),
        ("changes.csv", "timestamp,service,change_type,old_version,decoy\n", "columns"),
        ("label.json", "[", r"label\.json"),
        ("meta.json", "{}", "invalid meta.json"),
    ],
)
def test_broken_file_raises_run_load_error(
    tmp_path: Path, filename: str, content: str, match: str
) -> None:
    folder = make_run(tmp_path)
    (folder.root / filename).write_text(content, encoding="utf-8")
    with pytest.raises(RunLoadError, match=match):
        load_run(folder.root)


def test_meta_run_id_must_match_folder(tmp_path: Path) -> None:
    folder = make_run(tmp_path)
    meta = json.loads(folder.meta_path.read_text(encoding="utf-8"))
    meta["run_id"] = "R0009"
    folder.meta_path.write_text(json.dumps(meta), encoding="utf-8")
    with pytest.raises(RunLoadError, match="R0009"):
        load_run(folder.root)


def test_bad_log_line_names_file_and_line(tmp_path: Path) -> None:
    folder = make_run(tmp_path)
    (folder.logs_dir / "cart.jsonl").write_text('{"body": "ok"}\nnot json\n', encoding="utf-8")
    with pytest.raises(RunLoadError, match=r"cart\.jsonl:2"):
        load_run(folder.root)


def test_list_run_ids_ignores_other_entries(tmp_path: Path) -> None:
    make_run(tmp_path, "R0002")
    make_run(tmp_path, "R0001")
    (tmp_path / "run_log.csv").write_text("run_id\n", encoding="utf-8")
    (tmp_path / "scratch").mkdir()
    assert list_run_ids(tmp_path) == ["R0001", "R0002"]
    assert list_run_ids(tmp_path / "missing") == []


def test_orphan_group_keeps_its_spans(tmp_path: Path) -> None:
    folder = make_run(tmp_path)
    write_traces(folder, [otlp_group("cart", "zz", [("9", "8", False)])])
    assert read_spans(folder.traces_path)["parent_span_id"].tolist() == ["8"]


def test_run_folder_constants_still_match_loader_expectations() -> None:
    assert RunFolder.LOGS == "logs"
