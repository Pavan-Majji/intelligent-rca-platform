"""Tests for the demo connection check, with a fake network."""

import json

import httpx

from app.telemetry.doctor import DoctorReport, expected_trace_services, main, run_checks
from tests.conftest import make_settings

EXPECTED = expected_trace_services()


def fake_demo(*, prometheus_up=True, services=None, loadgen_state="running", rate="2.5"):
    """Build a transport that behaves like a healthy (or broken) demo."""
    seen = EXPECTED if services is None else services

    def handler(request: httpx.Request) -> httpx.Response:
        path, host_port = request.url.path, request.url.port
        if host_port == 9090:
            if not prometheus_up:
                raise httpx.ConnectError("refused", request=request)
            if path == "/-/ready":
                return httpx.Response(200, text="ready")
            query = request.url.params.get("query", "")
            if query.startswith("count by"):
                rows = [{"metric": {"service_name": s}, "value": [0, "1"]} for s in seen]
                return httpx.Response(200, json={"data": {"result": rows}})
            return httpx.Response(200, json={"data": {"result": [{"value": [0, rate]}]}})
        if path == "/jaeger/ui/api/services":
            return httpx.Response(200, json={"data": list(seen)})
        if path == "/grafana/api/health":
            return httpx.Response(200, json={"database": "ok"})
        if path == "/loadgen/stats/requests":
            return httpx.Response(200, json={"state": loadgen_state})
        if path == "/feature/api/read":
            return httpx.Response(200, json={"flags": {"cartFailure": {}}})
        if path == "/":
            return httpx.Response(200, text="shop")
        return httpx.Response(404)

    return httpx.MockTransport(handler)


def run(transport) -> DoctorReport:
    import asyncio

    return asyncio.run(run_checks(make_settings(), transport))


def by_name(report: DoctorReport) -> dict:
    return {r.name: r for r in report.results}


def test_healthy_demo_passes_everything():
    report = run(fake_demo())
    assert report.ok
    statuses = {r.name: r.status for r in report.results}
    assert statuses["web store"] == statuses["prometheus"] == statuses["jaeger"] == "ok"
    assert statuses["traffic"] == "ok"
    assert statuses["logs (opensearch)"] == "skip"


def test_prometheus_down_is_a_required_failure():
    report = run(fake_demo(prometheus_up=False))
    assert not report.ok
    assert by_name(report)["prometheus"].status == "fail"


def test_missing_services_are_reported_as_warning_with_names():
    report = run(fake_demo(services=[s for s in EXPECTED if s != "payment"]))
    jaeger = by_name(report)["jaeger"]
    assert jaeger.status == "warn" and "payment" in jaeger.detail
    assert report.ok  # a warning does not block


def test_stopped_load_generator_and_no_traffic_warn():
    report = run(fake_demo(loadgen_state="stopped", rate="0"))
    results = by_name(report)
    assert results["load generator"].status == "warn"
    assert results["traffic"].status == "warn"


def test_cli_exit_codes_and_json(capsys):
    assert main(["--json"], settings=make_settings(), transport=fake_demo()) == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["ok"] is True and len(payload["results"]) == 9

    assert main([], settings=make_settings(), transport=fake_demo(prometheus_up=False)) == 1
    assert "FIX THE FAILED CHECKS" in capsys.readouterr().out
