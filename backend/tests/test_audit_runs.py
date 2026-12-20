"""Tests for the run-folder audit and repair tool."""

import json
import shutil
from pathlib import Path

import httpx
import pytest

from app.runner.run_folder import RunFolder
from app.telemetry import audit_runs as audit
from app.telemetry import queries as q
from app.telemetry.audit_runs import FAIL, WARN, audit_run, audit_runs, repair_run
from app.telemetry.base import ExportError, TelemetryExporter
from tests.conftest import make_settings
from tests.run_helpers import END, START, default_trace_entries, make_run, otlp_group, write_traces

CATALOGUE = set(q.catalogue_service_names())


def findings(folder: RunFolder) -> set[tuple[str, str]]:
    return {(p.level, p.file) for p in audit_run(folder, CATALOGUE).problems}


def messages(folder: RunFolder, level: str, file: str) -> str:
    return " ".join(
        p.message
        for p in audit_run(folder, CATALOGUE).problems
        if (p.level, p.file) == (level, file)
    )


def test_clean_run_has_no_findings(tmp_path: Path) -> None:
    report = audit_run(make_run(tmp_path), CATALOGUE)
    assert report.problems == []
    assert report.ok


@pytest.mark.parametrize(
    "name", ["meta.json", "label.json", "changes.csv", "metrics.csv", "traces.json"]
)
def test_missing_file_fails(tmp_path: Path, name: str) -> None:
    folder = make_run(tmp_path)
    (folder.root / name).unlink()
    assert (FAIL, name) in findings(folder)
    assert "missing" in messages(folder, FAIL, name)


@pytest.mark.parametrize(
    "name", ["meta.json", "label.json", "changes.csv", "metrics.csv", "traces.json"]
)
def test_empty_file_fails(tmp_path: Path, name: str) -> None:
    folder = make_run(tmp_path)
    (folder.root / name).write_text("", encoding="utf-8")
    assert "empty" in messages(folder, FAIL, name)


def test_header_only_metrics_fails(tmp_path: Path) -> None:
    folder = make_run(tmp_path)
    folder.metrics_path.write_text("time,service,metric,value\n", encoding="utf-8")
    assert "no rows" in messages(folder, FAIL, "metrics.csv")


def test_metrics_with_unknown_service_fails(tmp_path: Path) -> None:
    folder = make_run(tmp_path)
    with folder.metrics_path.open("a", encoding="utf-8") as handle:
        handle.write("2026-12-23T10:22:00Z,not-a-service,request_rate,1\n")
    assert "not-a-service" in messages(folder, FAIL, "metrics.csv")


def test_metrics_outside_window_warns(tmp_path: Path) -> None:
    folder = make_run(tmp_path)
    meta = json.loads(folder.meta_path.read_text(encoding="utf-8"))
    meta["window_start"], meta["window_end"] = "2026-12-24T10:00:00Z", "2026-12-24T10:10:00Z"
    folder.meta_path.write_text(json.dumps(meta), encoding="utf-8")
    assert (WARN, "metrics.csv") in findings(folder)
    assert audit_run(folder, CATALOGUE).ok  # a warning does not fail the run


def test_few_metric_services_warns(tmp_path: Path) -> None:
    folder = make_run(tmp_path)
    from tests.run_helpers import write_metrics

    write_metrics(folder, services=["cart", "ad"])
    assert "only 2 services" in messages(folder, WARN, "metrics.csv")


def test_logs_folder_missing_or_all_empty_fails(tmp_path: Path) -> None:
    folder = make_run(tmp_path)
    for path in folder.logs_dir.iterdir():
        path.write_text("", encoding="utf-8")
    assert "all log files are empty" in messages(folder, FAIL, "logs")
    shutil.rmtree(folder.logs_dir)
    assert "missing" in messages(folder, FAIL, "logs")


def test_logs_without_service_name_warn(tmp_path: Path) -> None:
    folder = make_run(tmp_path)
    (folder.logs_dir / "unknown.jsonl").write_text('{"body": "x"}\n', encoding="utf-8")
    assert "no service name" in messages(folder, WARN, "logs")


def test_traces_with_lost_parent_spans_warn(tmp_path: Path) -> None:
    folder = make_run(tmp_path)
    entries = [
        e
        for e in default_trace_entries()
        if e["resource"]["attributes"][0]["value"]["stringValue"] != "checkout"
    ]
    write_traces(folder, entries)  # cart and payment lose their parent
    assert "missing parent" in messages(folder, WARN, "traces.json")


def test_traces_from_few_services_warn(tmp_path: Path) -> None:
    folder = make_run(tmp_path)
    write_traces(folder, [otlp_group("frontend", "aa", [("1", None, False)])])
    assert "only 1 services" in messages(folder, WARN, "traces.json")


def test_changes_with_extra_column_fails_the_leakage_contract(tmp_path: Path) -> None:
    folder = make_run(tmp_path)
    folder.changes_path.write_text(
        "timestamp,service,change_type,old_version,decoy\n", encoding="utf-8"
    )
    assert "columns" in messages(folder, FAIL, "changes.csv")


def test_header_only_changes_is_only_a_warning(tmp_path: Path) -> None:
    folder = make_run(tmp_path)
    folder.changes_path.write_text(
        "timestamp,service,change_type,old_version,new_version\n", encoding="utf-8"
    )
    assert findings(folder) == {(WARN, "changes.csv")}


def test_label_must_be_a_non_empty_object(tmp_path: Path) -> None:
    folder = make_run(tmp_path)
    folder.label_path.write_text("{}", encoding="utf-8")
    assert (FAIL, "label.json") in findings(folder)


def test_audit_runs_counts_expected_and_reads_run_log(tmp_path: Path) -> None:
    make_run(tmp_path, "R0001")
    broken = make_run(tmp_path, "R0002")
    broken.metrics_path.write_text("", encoding="utf-8")
    (tmp_path / "run_log.csv").write_text(
        "run_id,fault_type,target_service,window_start,window_end,status,reason\n"
        "R0002,api_timeout,cart,a,b,failed,Jaeger returned 0 traces\n",
        encoding="utf-8",
    )
    result = audit_runs(tmp_path, CATALOGUE, expected=20)
    assert [r.run_id for r in result.reports] == ["R0001", "R0002"]
    assert result.ok_count == 1
    assert not result.passed
    assert "failed: Jaeger returned 0 traces" in result.reports[1].log_status
    text = audit.format_result(result)
    assert "Expected 20 runs but found 2 folders." in text
    assert "1 of 2 run folders are OK" in text


def test_all_ok_and_enough_runs_passes(tmp_path: Path) -> None:
    make_run(tmp_path, "R0001")
    assert audit_runs(tmp_path, CATALOGUE, expected=1).passed
    assert not audit_runs(tmp_path, CATALOGUE, expected=2).passed


# ---- repair ----------------------------------------------------------------------------


class RestoringExporter(TelemetryExporter):
    """Fake exporter that writes back saved good content and records the call."""

    def __init__(self, name: str, target: str, content: str | None, calls: list[str]) -> None:
        self.name = name  # instance attribute is enough for this fake
        self._target, self._content, self._calls = target, content, calls

    def export(self, start, end, out_dir: Path) -> int:
        self._calls.append(self.name)
        assert (start, end) == (START, END)  # exact window from meta.json
        if self._content is None:
            raise ExportError("Jaeger returned 0 traces")
        (out_dir / self._target).write_text(self._content, encoding="utf-8")
        return 1


def test_repair_rewrites_only_failed_files(tmp_path: Path) -> None:
    folder = make_run(tmp_path)
    good_metrics = folder.metrics_path.read_text(encoding="utf-8")
    good_traces = folder.traces_path.read_text(encoding="utf-8")
    logs_before = {p.name: p.read_bytes() for p in folder.logs_dir.iterdir()}
    folder.metrics_path.write_text("", encoding="utf-8")
    folder.traces_path.unlink()

    calls: list[str] = []
    exporters = [
        RestoringExporter("metrics", "metrics.csv", good_metrics, calls),
        RestoringExporter("traces", "traces.json", good_traces, calls),
        RestoringExporter("logs", "logs/should_not_exist.txt", "x", calls),
    ]
    report = audit_run(folder, CATALOGUE)
    notes = repair_run(folder, report, exporters)

    assert sorted(calls) == ["metrics", "traces"]  # logs passed, so its exporter never ran
    assert len(notes) == 2 and all("re-exported" in n for n in notes)
    assert {p.name: p.read_bytes() for p in folder.logs_dir.iterdir()} == logs_before
    assert audit_run(folder, CATALOGUE).problems == []


def test_repair_reports_export_errors(tmp_path: Path) -> None:
    folder = make_run(tmp_path)
    folder.traces_path.unlink()
    calls: list[str] = []
    notes = repair_run(
        folder,
        audit_run(folder, CATALOGUE),
        [RestoringExporter("traces", "traces.json", None, calls)],
    )
    assert "could not re-export traces" in notes[0]
    assert not folder.traces_path.exists()


def test_repair_needs_a_valid_meta(tmp_path: Path) -> None:
    folder = make_run(tmp_path)
    folder.meta_path.unlink()
    folder.metrics_path.write_text("", encoding="utf-8")
    calls: list[str] = []
    notes = repair_run(
        folder,
        audit_run(folder, CATALOGUE),
        [RestoringExporter("metrics", "metrics.csv", "x", calls)],
    )
    assert "re-run this run id" in notes[0]
    assert calls == []


def test_repair_leaves_files_it_does_not_own_alone(tmp_path: Path) -> None:
    folder = make_run(tmp_path)
    folder.label_path.unlink()  # Teja's file: reported, never repaired
    calls: list[str] = []
    assert (
        repair_run(
            folder, audit_run(folder, CATALOGUE), [RestoringExporter("metrics", "m", "x", calls)]
        )
        == []
    )
    assert calls == []


# ---- command line ----------------------------------------------------------------------


def settings_for(tmp_path: Path):
    return make_settings(
        runs_dir=tmp_path,
        prometheus_url="http://prom",
        jaeger_url="http://jaeger/jaeger/ui",
        opensearch_url="http://os:9200",
    )


def test_cli_exit_codes(tmp_path: Path, monkeypatch, capsys) -> None:
    monkeypatch.setattr(audit, "get_settings", lambda: settings_for(tmp_path))
    make_run(tmp_path)
    assert audit.main(["--expected", "1"]) == 0
    assert "1 of 1 run folders are OK" in capsys.readouterr().out
    assert audit.main(["--expected", "20"]) == 1


def fake_demo(request: httpx.Request) -> httpx.Response:
    path = request.url.path
    if path.endswith("/query_range"):
        series = {"metric": {"service_name": "cart"}, "values": [[START.timestamp() + 60, "2"]]}
        return httpx.Response(200, json={"status": "success", "data": {"result": [series]}})
    if path.endswith("/api/v3/services"):
        return httpx.Response(200, json={"services": ["cart"]})
    if path.endswith("/api/v3/traces"):
        group = otlp_group("cart", "tt", [("1", None, False)])
        return httpx.Response(200, json={"result": {"resourceSpans": [group]}})
    if request.method == "DELETE":
        return httpx.Response(200, json={})
    if path.endswith("/_search/scroll"):
        return httpx.Response(200, json={"_scroll_id": "s", "hits": {"hits": []}})
    doc = {
        "@timestamp": "2026-12-23T10:22:00Z",
        "body": "hi",
        "resource": {"service": {"name": "cart"}},
    }
    return httpx.Response(200, json={"_scroll_id": "s", "hits": {"hits": [{"_source": doc}]}})


def test_cli_repair_re_exports_the_failed_file_with_the_runs_window(
    tmp_path: Path, monkeypatch, capsys
) -> None:
    monkeypatch.setattr(audit, "get_settings", lambda: settings_for(tmp_path))
    folder = make_run(tmp_path)
    folder.metrics_path.unlink()
    traces_before = folder.traces_path.read_bytes()

    code = audit.main(["--repair"], transport=httpx.MockTransport(fake_demo))

    out = capsys.readouterr().out
    assert code == 0
    assert "re-exported metrics" in out
    assert "After repair" in out
    assert folder.metrics_path.stat().st_size > 0
    assert folder.traces_path.read_bytes() == traces_before  # untouched
