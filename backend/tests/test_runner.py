"""Unit tests for the automated ExperimentRunner."""

import csv
import json
from datetime import UTC, datetime, timedelta
from pathlib import Path

import httpx

from app.core.config import Settings
from app.domain.enums import FaultType
from app.runner.experiment_runner import ExperimentRunner, FaultWindow


def _mock_transport() -> httpx.MockTransport:
    def handler(request: httpx.Request) -> httpx.Response:
        path = request.url.path
        if path.endswith("/query_range"):
            return httpx.Response(
                200,
                json={
                    "status": "success",
                    "data": {
                        "resultType": "matrix",
                        "result": [
                            {"metric": {"service_name": "payment"}, "values": [[1798021200, "1.5"]]}
                        ],
                    },
                },
            )
        if path.endswith("/api/v3/services"):
            return httpx.Response(200, json={"services": ["payment"]})
        if path.endswith("/api/v3/traces"):
            return httpx.Response(200, json={"data": [{"traceID": "t1"}]})
        if path.endswith("/_search"):
            return httpx.Response(
                200,
                json={
                    "_scroll_id": "s1",
                    "hits": {
                        "hits": [
                            {
                                "_source": {
                                    "@timestamp": "2026-12-18T14:01:36Z",
                                    "resource": {"service": {"name": "payment"}},
                                    "severityText": "ERROR",
                                    "body": "timeout",
                                }
                            }
                        ]
                    },
                },
            )
        if path.endswith("/_search/scroll"):
            return httpx.Response(200, json={"_scroll_id": "s1", "hits": {"hits": []}})
        return httpx.Response(404)

    return httpx.MockTransport(handler)


def test_runner_completes_full_run_and_writes_logs(tmp_path: Path) -> None:
    settings = Settings(
        prometheus_url="http://prom",
        jaeger_url="http://jaeger/jaeger/ui",
        opensearch_url="http://opensearch",
    )

    def fake_fault(fault_type: FaultType, target: str, duration: int) -> FaultWindow:
        now = datetime.now(UTC)
        return FaultWindow(start=now, end=now + timedelta(seconds=duration))

    runner = ExperimentRunner(
        settings=settings,
        runs_dir=tmp_path,
        fault_fn=fake_fault,
        sleep_fn=lambda _: None,
        transport=_mock_transport(),
    )
    result = runner.run_one(
        run_id="R0001",
        fault_type=FaultType.API_TIMEOUT,
        target_service="payment",
        duration_sec=60,
        normal_window_sec=0,
    )

    assert result["status"] == "ok"
    assert (tmp_path / "R0001" / "meta.json").exists()
    meta = json.loads((tmp_path / "R0001" / "meta.json").read_text(encoding="utf-8"))
    assert meta["run_id"] == "R0001"
    assert meta["target_service"] == "payment"

    with (tmp_path / "run_log.csv").open(encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh))
    assert len(rows) == 1
    assert rows[0]["status"] == "ok"


def test_runner_records_failure_when_fault_script_fails(tmp_path: Path) -> None:
    def failing_fault(fault_type: FaultType, target: str, duration: int) -> FaultWindow:
        raise RuntimeError("container not found")

    runner = ExperimentRunner(
        runs_dir=tmp_path,
        fault_fn=failing_fault,
        sleep_fn=lambda _: None,
        transport=_mock_transport(),
    )
    result = runner.run_one(
        run_id="R0002",
        fault_type=FaultType.SERVICE_CRASH,
        target_service="cart",
        duration_sec=60,
        normal_window_sec=0,
    )

    assert result["status"] == "failed"
    assert "container not found" in str(result["reason"])
    with (tmp_path / "run_log.csv").open(encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh))
    assert len(rows) == 1
    assert rows[0]["status"] == "failed"
