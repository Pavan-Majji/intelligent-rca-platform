"""Builds a complete, valid run folder (in the real file formats) for loader/audit tests."""

import csv
import json
from datetime import UTC, datetime, timedelta
from pathlib import Path

from app.domain.enums import FaultType
from app.faults.changes import CHANGES_COLUMNS
from app.runner.run_folder import RunFolder, RunMeta
from app.telemetry import queries as q

START = datetime(2026, 12, 23, 10, 20, tzinfo=UTC)
END = START + timedelta(minutes=10)
SERVICES = q.catalogue_service_names()[:12]
START_NS = int(START.timestamp() * 1_000_000_000)


def otlp_group(service: str, trace_id: str, spans: list[tuple[str, str | None, bool]]) -> dict:
    """One Jaeger v3 entry: the spans (id, parent id, is_error) of one service in one trace."""
    return {
        "resource": {"attributes": [{"key": "service.name", "value": {"stringValue": service}}]},
        "scopeSpans": [
            {
                "spans": [
                    {
                        "traceId": trace_id,
                        "spanId": span_id,
                        "parentSpanId": parent or "",
                        "name": f"{service}.op",
                        "startTimeUnixNano": str(START_NS + 5_000_000_000),
                        "endTimeUnixNano": str(START_NS + 5_000_000_000 + 12_000_000),
                        "status": {"code": "STATUS_CODE_ERROR"} if is_error else {},
                    }
                    for span_id, parent, is_error in spans
                ]
            }
        ],
    }


def default_trace_entries() -> list[dict]:
    """Two traces over seven services; trace ``aa`` has one entry per service."""
    return [
        otlp_group("frontend-proxy", "aa", [("1", None, False)]),
        otlp_group("frontend", "aa", [("2", "1", False)]),
        otlp_group("checkout", "aa", [("3", "2", False)]),
        otlp_group("cart", "aa", [("4", "3", True)]),
        otlp_group("product-catalog", "aa", [("5", "2", False)]),
        otlp_group("payment", "aa", [("6", "3", False)]),
        otlp_group("frontend-proxy", "bb", [("7", None, False)]),
        otlp_group("ad", "bb", [("8", "7", False)]),
    ]


def write_traces(folder: RunFolder, entries: list[dict]) -> None:
    document = {"window_start": "x", "window_end": "y", "trace_count": 2, "traces": entries}
    folder.traces_path.write_text(json.dumps(document), encoding="utf-8")


def write_metrics(folder: RunFolder, services: list[str] = SERVICES) -> None:
    with folder.metrics_path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(["time", "service", "metric", "value"])
        for metric in q.METRIC_QUERIES:
            for service in services:
                for minute in (2, 3):
                    stamp = (START + timedelta(minutes=minute)).strftime("%Y-%m-%dT%H:%M:%SZ")
                    writer.writerow([stamp, service, metric, "1.5"])


def write_logs(folder: RunFolder) -> None:
    jsonl = {
        "cart": [
            {"@timestamp": "2026-12-23T10:21:00Z", "body": "order placed", "severityText": "INFO"},
            {"@timestamp": "2026-12-23T10:21:05Z", "body": "boom", "severityText": "Error"},
        ],
        "ad": [{"@timestamp": "2026-12-23T10:21:07Z", "message": "WARNING: slow ad"}],
        "checkout": [{"@timestamp": "2026-12-23T10:22:00Z", "body": "ok", "severity": "debug"}],
    }
    for service, docs in jsonl.items():
        text = "\n".join(json.dumps(doc) for doc in docs) + "\n"
        (folder.logs_dir / f"{service}.jsonl").write_text(text, encoding="utf-8")
    docker = {
        "frontend": "2026-12-23T10:21:01.123456789Z GET /cart ERROR upstream reset\n",
        "payment": "2026-12-23T10:21:02Z plain line\n\n2026-12-23T10:21:03Z WARN retrying\n",
    }
    for service, text in docker.items():
        (folder.logs_dir / f"{service}.log").write_text(text, encoding="utf-8")


def make_run(runs_dir: Path, run_id: str = "R0001") -> RunFolder:
    """Create a run folder that passes every audit check with no warnings."""
    folder = RunFolder(runs_dir, run_id)
    folder.create()
    meta = RunMeta(
        run_id=run_id,
        fault_type=FaultType("api_timeout"),
        target_service="cart",
        window_start=START,
        window_end=END,
    )
    folder.write_meta(meta)
    write_metrics(folder)
    write_traces(folder, default_trace_entries())
    write_logs(folder)
    with folder.changes_path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(CHANGES_COLUMNS)
        writer.writerow(["2026-12-23T10:22:00Z", "cart", "config", "v1", "v2"])
    folder.label_path.write_text(json.dumps({"root_cause_service": "cart"}), encoding="utf-8")
    return folder
