"""Tests for the telemetry exporters, with fake HTTP and a fake ``docker`` command."""

import csv
import json
import subprocess
from datetime import UTC, datetime, timedelta
from pathlib import Path

import httpx
import pytest

from app.runner.run_folder import RunFolder
from app.telemetry import logs_exporter, metrics_exporter, traces_exporter
from app.telemetry import sample_export as cli
from app.telemetry.base import ExportError, run_exporters
from app.telemetry.factory import build_exporters
from app.telemetry.logs_exporter import (
    DockerLogsExporter,
    OpenSearchLogsExporter,
    lookup,
    safe_file_stem,
)
from app.telemetry.metrics_exporter import PrometheusMetricsExporter
from app.telemetry.queries import catalogue_service_names
from app.telemetry.traces_exporter import JaegerTracesExporter
from tests.conftest import make_settings

END = datetime(2026, 12, 23, 10, 30, tzinfo=UTC)
START = END - timedelta(minutes=10)
PROM, JAEGER, OPENSEARCH = "http://prom", "http://jaeger/jaeger/ui", "http://os:9200"


def client_for(handler) -> httpx.Client:
    return httpx.Client(transport=httpx.MockTransport(handler))


def series(service: str | None, *values: str) -> dict:
    metric = {"service_name": service} if service else {}
    points = [[START.timestamp() + 60 * i, v] for i, v in enumerate(values)]
    return {"metric": metric, "values": points}


def prom_reply(result: list[dict]) -> httpx.Response:
    return httpx.Response(200, json={"status": "success", "data": {"result": result}})


# ---- contract -------------------------------------------------------------------------


def test_file_names_match_the_run_folder_contract() -> None:
    assert metrics_exporter.METRICS_FILE == RunFolder.METRICS
    assert traces_exporter.TRACES_FILE == RunFolder.TRACES
    assert logs_exporter.LOGS_DIR == RunFolder.LOGS


def test_exporter_names_are_distinct_and_short() -> None:
    assert PrometheusMetricsExporter.name == "metrics"
    assert JaegerTracesExporter.name == "traces"
    assert OpenSearchLogsExporter.name == DockerLogsExporter.name == "logs"


@pytest.mark.parametrize("bad_window", [(START.replace(tzinfo=None), END), (END, START)])
def test_naive_or_reversed_window_is_rejected(tmp_path: Path, bad_window) -> None:
    exporter = PrometheusMetricsExporter(client_for(lambda r: prom_reply([])), PROM, {"a": "x"})
    with pytest.raises(ValueError):
        exporter.export(*bad_window, tmp_path)


# ---- metrics --------------------------------------------------------------------------


def test_metrics_csv_uses_contract_columns_and_is_sorted(tmp_path: Path) -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.params["query"] == "q_rate":
            return prom_reply([series("cart", "1.5", "2.0"), series("ad", "0.5")])
        return prom_reply([])

    exporter = PrometheusMetricsExporter(
        client_for(handler), PROM, {"request_rate": "q_rate", "latency": "q_missing"}
    )
    assert exporter.export(START, END, tmp_path) == 3
    rows = list(csv.reader((tmp_path / "metrics.csv").open(encoding="utf-8")))
    assert rows[0] == ["time", "service", "metric", "value"]
    assert rows[1] == ["2026-12-23T10:20:00Z", "ad", "request_rate", "0.5"]
    assert [r[1] for r in rows[1:]] == ["ad", "cart", "cart"]
    assert exporter.empty_queries == ["latency"]


def test_metrics_drops_nan_and_series_without_service(tmp_path: Path) -> None:
    result = [series("cart", "NaN", "3"), series(None, "9"), series("ad", "+Inf")]
    exporter = PrometheusMetricsExporter(
        client_for(lambda r: prom_reply(result)), PROM, {"request_rate": "x"}
    )
    assert exporter.export(START, END, tmp_path) == 1
    assert "9" not in (tmp_path / "metrics.csv").read_text().splitlines()[1]


def test_metrics_zero_rows_raises(tmp_path: Path) -> None:
    exporter = PrometheusMetricsExporter(client_for(lambda r: prom_reply([])), PROM, {"a": "x"})
    with pytest.raises(ExportError, match="0 metric rows"):
        exporter.export(START, END, tmp_path)
    assert not (tmp_path / "metrics.csv").exists()


def test_metrics_http_error_names_url_and_window(tmp_path: Path) -> None:
    exporter = PrometheusMetricsExporter(
        client_for(lambda r: httpx.Response(500)), PROM, {"a": "x"}
    )
    with pytest.raises(ExportError) as caught:
        exporter.export(START, END, tmp_path)
    assert "http://prom/api/v1/query_range" in str(caught.value)
    assert "2026-12-23T10:20:00Z - 2026-12-23T10:30:00Z" in str(caught.value)


def test_metrics_prometheus_error_status_raises(tmp_path: Path) -> None:
    reply = httpx.Response(200, json={"status": "error", "error": "bad query"})
    exporter = PrometheusMetricsExporter(client_for(lambda r: reply), PROM, {"a": "x"})
    with pytest.raises(ExportError, match="bad query"):
        exporter.export(START, END, tmp_path)


# ---- traces ---------------------------------------------------------------------------


def jaeger_handler(traces_by_service: dict[str, list[dict]]):
    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path.endswith("/api/services") or request.url.path.endswith(
            "/api/v3/services"
        ):
            return httpx.Response(200, json={"data": list(traces_by_service)})
        svc = request.url.params.get("query.service_name") or request.url.params["service"]
        return httpx.Response(200, json={"data": traces_by_service[svc]})

    return handler


def test_traces_are_deduplicated_and_use_microseconds(tmp_path: Path) -> None:
    seen: list[httpx.Request] = []
    inner = jaeger_handler(
        {"cart": [{"traceID": "t1"}, {"traceID": "t2"}], "ad": [{"traceID": "t1"}]}
    )

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        return inner(request)

    exporter = JaegerTracesExporter(client_for(handler), JAEGER)
    assert exporter.export(START, END, tmp_path) == 2
    saved = json.loads((tmp_path / "traces.json").read_text(encoding="utf-8"))
    assert saved["trace_count"] == 2
    assert saved["services"] == ["ad", "cart"]
    assert saved["window_start"] == "2026-12-23T10:20:00Z"
    trace_call = next(r for r in seen if r.url.path.endswith("/api/v3/traces"))
    assert trace_call.url.params["query.start_time_min"] == "2026-12-23T10:20:00Z"


def otlp_group(service: str, trace_id: str, span_id: str) -> dict:
    """One Jaeger v3 entry: the spans of one service inside one trace."""
    return {
        "resource": {"attributes": [{"key": "service.name", "value": {"stringValue": service}}]},
        "scopeSpans": [{"spans": [{"traceId": trace_id, "spanId": span_id, "name": "op"}]}],
    }


def test_v3_trace_across_two_services_keeps_every_span(tmp_path: Path) -> None:
    frontend, cart = otlp_group("frontend", "aa", "1"), otlp_group("cart", "aa", "2")
    # Both service queries return the same complete trace (two entries each time).
    handler = jaeger_handler({"cart": [frontend, cart], "frontend": [frontend, cart]})
    assert JaegerTracesExporter(client_for(handler), JAEGER).export(START, END, tmp_path) == 1
    saved = json.loads((tmp_path / "traces.json").read_text(encoding="utf-8"))
    span_ids = sorted(
        span["spanId"]
        for entry in saved["traces"]
        for scope in entry["scopeSpans"]
        for span in scope["spans"]
    )
    assert span_ids == ["1", "2"]  # no span lost, no span repeated
    assert saved["trace_count"] == 1


def test_traces_report_truncated_services(tmp_path: Path) -> None:
    handler = jaeger_handler({"cart": [{"traceID": "t1"}, {"traceID": "t2"}]})
    exporter = JaegerTracesExporter(client_for(handler), JAEGER, limit=2)
    exporter.export(START, END, tmp_path)
    assert exporter.truncated_services == ["cart"]


def test_traces_zero_raises(tmp_path: Path) -> None:
    exporter = JaegerTracesExporter(client_for(jaeger_handler({"cart": []})), JAEGER)
    with pytest.raises(ExportError, match="0 traces"):
        exporter.export(START, END, tmp_path)


def test_traces_no_services_raises(tmp_path: Path) -> None:
    exporter = JaegerTracesExporter(client_for(jaeger_handler({})), JAEGER)
    with pytest.raises(ExportError, match="no services"):
        exporter.export(START, END, tmp_path)


# ---- logs: OpenSearch -----------------------------------------------------------------


def opensearch_handler(pages: list[list[dict]], calls: list[str]):
    remaining = iter(pages + [[]])

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(request.method)
        if request.method == "DELETE":
            return httpx.Response(200, json={})
        hits = [{"_source": doc} for doc in next(remaining)]
        return httpx.Response(200, json={"_scroll_id": "s1", "hits": {"hits": hits}})

    return handler


def test_opensearch_splits_logs_by_service_and_clears_scroll(tmp_path: Path) -> None:
    calls: list[str] = []
    pages = [
        [
            {"resource": {"service": {"name": "cart"}}, "body": "a"},
            {"resource.service.name": "ad", "body": "b"},
        ],
        [{"resource": {"service": {"name": "cart"}}, "body": "c"}],
    ]
    exporter = OpenSearchLogsExporter(client_for(opensearch_handler(pages, calls)), OPENSEARCH)
    assert exporter.export(START, END, tmp_path) == 3
    cart = (tmp_path / "logs" / "cart.jsonl").read_text(encoding="utf-8").splitlines()
    assert [json.loads(line)["body"] for line in cart] == ["a", "c"]
    assert (tmp_path / "logs" / "ad.jsonl").is_file()
    assert calls[-1] == "DELETE"


def test_opensearch_docs_without_service_go_to_unknown(tmp_path: Path) -> None:
    pages = [[{"body": "x"}]]
    exporter = OpenSearchLogsExporter(client_for(opensearch_handler(pages, [])), OPENSEARCH)
    assert exporter.export(START, END, tmp_path) == 1
    assert (tmp_path / "logs" / "unknown.jsonl").is_file()


def test_opensearch_zero_documents_raises(tmp_path: Path) -> None:
    exporter = OpenSearchLogsExporter(client_for(opensearch_handler([], [])), OPENSEARCH)
    with pytest.raises(ExportError, match="0 log documents"):
        exporter.export(START, END, tmp_path)


def test_opensearch_http_error_names_url(tmp_path: Path) -> None:
    exporter = OpenSearchLogsExporter(client_for(lambda r: httpx.Response(400)), OPENSEARCH)
    with pytest.raises(ExportError, match="otel-logs-"):
        exporter.export(START, END, tmp_path)


def test_lookup_handles_flat_and_nested_keys() -> None:
    assert lookup({"a.b": 1}, "a.b") == 1
    assert lookup({"a": {"b": 2}}, "a.b") == 2
    assert lookup({"a": 3}, "a.b") is None


@pytest.mark.parametrize(
    ("raw", "expected"),
    [("cart", "cart"), ("../../etc", "_.._etc"), ("..", "unknown"), ("a b/c", "a_b_c")],
)
def test_safe_file_stem_blocks_path_tricks(raw: str, expected: str) -> None:
    assert safe_file_stem(raw) == expected


# ---- logs: docker ---------------------------------------------------------------------


def fake_docker(outputs: dict[str, tuple[int, str, str]]):
    def run(command: list[str], **kwargs) -> subprocess.CompletedProcess:
        code, out, err = outputs.get(command[-1], (1, "", "no such container"))
        return subprocess.CompletedProcess(command, code, out, err)

    return run


def test_docker_logs_written_per_service_and_missing_containers_skipped(tmp_path: Path) -> None:
    run = fake_docker({"cart": (0, "line1\n\nline2\n", "err1\n")})
    exporter = DockerLogsExporter(["cart", "ad"], run=run)
    assert exporter.export(START, END, tmp_path) == 3
    assert (tmp_path / "logs" / "cart.log").read_text(encoding="utf-8").count("\n") == 2
    assert not (tmp_path / "logs" / "ad.log").exists()


def test_docker_logs_zero_lines_raises(tmp_path: Path) -> None:
    exporter = DockerLogsExporter(["cart"], run=fake_docker({"cart": (0, "", "")}))
    with pytest.raises(ExportError, match="0 lines"):
        exporter.export(START, END, tmp_path)


def test_docker_missing_binary_is_skipped_then_fails(tmp_path: Path) -> None:
    def run(command, **kwargs):
        raise FileNotFoundError("docker")

    with pytest.raises(ExportError):
        DockerLogsExporter(["cart"], run=run).export(START, END, tmp_path)


# ---- factory and runner integration ---------------------------------------------------


def test_factory_returns_three_exporters_in_order() -> None:
    settings = make_settings(opensearch_url=OPENSEARCH)
    with httpx.Client() as client:
        exporters = build_exporters(settings, client)
    assert [e.name for e in exporters] == ["metrics", "traces", "logs"]
    assert isinstance(exporters[2], OpenSearchLogsExporter)


def test_factory_auto_falls_back_to_docker_without_opensearch() -> None:
    with httpx.Client() as client:
        exporters = build_exporters(make_settings(), client)
    assert isinstance(exporters[2], DockerLogsExporter)


def test_factory_opensearch_without_url_is_an_error() -> None:
    with httpx.Client() as client, pytest.raises(ValueError, match="RCA_OPENSEARCH_URL"):
        build_exporters(make_settings(), client, logs_source="opensearch")


def test_docker_exporter_gets_every_catalogue_service() -> None:
    assert "valkey-cart" in catalogue_service_names()
    assert len(catalogue_service_names()) == 18


def healthy_demo(request: httpx.Request) -> httpx.Response:
    path = request.url.path
    if path.endswith("/query_range"):
        return prom_reply([series("cart", "1", "2")])
    if path.endswith("/api/services") or path.endswith("/api/v3/services"):
        return httpx.Response(200, json={"data": ["cart"]})
    if path.endswith("/api/traces") or path.endswith("/api/v3/traces"):
        return httpx.Response(200, json={"data": [{"traceID": "t1"}]})
    if request.method == "DELETE":
        return httpx.Response(200, json={})
    doc = {"resource": {"service": {"name": "cart"}}, "body": "hello"}
    return httpx.Response(200, json={"_scroll_id": "s", "hits": {"hits": [{"_source": doc}]}})


def test_runner_style_call_fills_the_run_folder(tmp_path: Path) -> None:
    folder = RunFolder(tmp_path, "R0001")
    folder.create()
    settings = make_settings(prometheus_url=PROM, jaeger_url=JAEGER, opensearch_url=OPENSEARCH)
    # Only the first scroll page has a hit; later pages must be empty.
    state = {"scroll_calls": 0}

    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path.endswith("/_search/scroll") and request.method == "POST":
            state["scroll_calls"] += 1
            return httpx.Response(200, json={"_scroll_id": "s", "hits": {"hits": []}})
        return healthy_demo(request)

    with client_for(handler) as client:
        counts = run_exporters(build_exporters(settings, client), START, END, folder.root)

    assert counts == {"metrics": 12, "traces": 1, "logs": 1}
    # Only the files owned by Pavan (meta) and Teja (changes, label) are still missing.
    assert folder.missing_files() == ["meta.json", "changes.csv", "label.json"]


# ---- command line ---------------------------------------------------------------------


def test_cli_success_writes_meta_and_files(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setattr(
        cli,
        "get_settings",
        lambda: make_settings(prometheus_url=PROM, jaeger_url=JAEGER, opensearch_url=OPENSEARCH),
    )

    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path.endswith("/_search/scroll") and request.method == "POST":
            return httpx.Response(200, json={"_scroll_id": "s", "hits": {"hits": []}})
        return healthy_demo(request)

    code = cli.main(
        ["--end", "2026-12-23T10:30:00Z", "--out-root", str(tmp_path), "--name", "s1"],
        transport=httpx.MockTransport(handler),
    )
    assert code == 0
    meta = json.loads((tmp_path / "s1" / "meta.json").read_text(encoding="utf-8"))
    assert meta["status"] == "completed"
    assert meta["counts"] == {"metrics": 12, "traces": 1, "logs": 1}
    assert meta["window_start"] == "2026-12-23T10:20:00Z"


def test_cli_failure_exits_1_and_records_the_error(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setattr(cli, "get_settings", lambda: make_settings(opensearch_url=OPENSEARCH))
    code = cli.main(
        ["--end", "2026-12-23T10:30:00Z", "--out-root", str(tmp_path), "--name", "bad"],
        transport=httpx.MockTransport(lambda r: httpx.Response(500)),
    )
    meta = json.loads((tmp_path / "bad" / "meta.json").read_text(encoding="utf-8"))
    assert code == 1
    assert meta["status"] == "failed"
    assert "query_range" in meta["error"]


def test_cli_refuses_to_overwrite_without_force(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setattr(cli, "get_settings", lambda: make_settings())
    (tmp_path / "s1").mkdir()
    code = cli.main(["--out-root", str(tmp_path), "--name", "s1"])
    assert code == 2


def test_parse_extra_queries() -> None:
    assert cli.parse_extra_queries(["cpu=sum(x)"]) == {"cpu": "sum(x)"}
    with pytest.raises(SystemExit):
        cli.parse_extra_queries(["broken"])
