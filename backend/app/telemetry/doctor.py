"""Connection check ("doctor") for the OpenTelemetry Demo.

Run it after starting the demo, and before every experiment campaign::

    python -m app.telemetry.doctor            # human-readable report
    python -m app.telemetry.doctor --json     # machine-readable (for the runner)

It only uses HTTP, so it works the same on Windows, Linux and Mac. Exit code:
0 = every *required* check passed, 1 = at least one required check failed.

Status meaning: ok (works), warn (works but needs attention), fail (broken),
skip (not configured).
"""

import argparse
import asyncio
import json
import sys
from collections.abc import Sequence
from dataclasses import asdict, dataclass
from typing import Any, Literal

import httpx

from app.core.config import Settings, get_settings
from app.db.seed import SEED_DIR

Status = Literal["ok", "warn", "fail", "skip"]

# Metric and label seen in the demo's own Grafana dashboards (spanmetrics connector).
SPAN_CALLS_METRIC = "traces_span_metrics_calls_total"
SERVICE_LABEL = "service_name"


@dataclass(frozen=True)
class CheckResult:
    """Outcome of one check."""

    name: str
    status: Status
    detail: str
    required: bool = False


@dataclass(frozen=True)
class DoctorReport:
    """All check results plus the overall verdict."""

    results: list[CheckResult]

    @property
    def ok(self) -> bool:
        """True when no *required* check failed."""
        return not any(r.required and r.status == "fail" for r in self.results)

    def to_dict(self) -> dict[str, Any]:
        return {"ok": self.ok, "results": [asdict(r) for r in self.results]}


def expected_trace_services() -> list[str]:
    """Services that should appear in traces (applications and the gateway)."""
    payload = json.loads((SEED_DIR / "services.json").read_text(encoding="utf-8"))
    return sorted(s["name"] for s in payload["services"] if s["kind"] in ("application", "gateway"))


def _compare(seen: set[str], expected: Sequence[str]) -> tuple[list[str], list[str]]:
    missing = sorted(set(expected) - seen)
    extra = sorted(seen - set(expected))
    return missing, extra


class DemoDoctor:
    """Runs all connection checks concurrently."""

    def __init__(
        self, settings: Settings, client: httpx.AsyncClient, expected_services: Sequence[str]
    ) -> None:
        self._s = settings
        self._client = client
        self._expected = list(expected_services)

    async def run(self) -> DoctorReport:
        results = await asyncio.gather(
            self._web_store(),
            self._grafana(),
            self._load_generator(),
            self._flagd_ui(),
            self._prometheus_ready(),
            self._prometheus_services(),
            self._prometheus_traffic(),
            self._jaeger_services(),
            self._opensearch_logs(),
        )
        return DoctorReport(results=list(results))

    # ---------- helpers ----------
    async def _get(self, url: str, params: dict | None = None) -> tuple[httpx.Response | None, str]:
        try:
            return await self._client.get(url, params=params), ""
        except httpx.HTTPError as exc:
            return None, f"{type(exc).__name__} {exc}".strip()

    async def _get_json(self, url: str, params: dict | None = None) -> tuple[Any | None, str]:
        """Return (parsed JSON, "") or (None, reason)."""
        response, error = await self._get(url, params)
        if response is None:
            return None, f"cannot reach {url} ({error})"
        if response.status_code != 200:
            return None, f"{url} answered HTTP {response.status_code}"
        try:
            return response.json(), ""
        except ValueError:
            return None, f"{url} did not return JSON"

    # ---------- checks ----------
    async def _web_store(self) -> CheckResult:
        url = f"{self._s.demo_base_url}/"
        response, error = await self._get(url)
        if response is None:
            return CheckResult(
                "web store", "fail", f"cannot reach {url} ({error}). Is the demo running?", True
            )
        ok = response.status_code < 400
        return CheckResult(
            "web store", "ok" if ok else "fail", f"{url} -> HTTP {response.status_code}", True
        )

    async def _grafana(self) -> CheckResult:
        body, problem = await self._get_json(f"{self._s.demo_base_url}/grafana/api/health")
        if body is None:
            return CheckResult("grafana", "warn", problem)
        return CheckResult("grafana", "ok", f"database {body.get('database', '?')}")

    async def _load_generator(self) -> CheckResult:
        body, problem = await self._get_json(f"{self._s.demo_base_url}/loadgen/stats/requests")
        if body is None:
            return CheckResult("load generator", "warn", problem)
        state = body.get("state", "unknown")
        if state in ("running", "spawning"):
            return CheckResult("load generator", "ok", f"state {state}")
        return CheckResult(
            "load generator",
            "warn",
            f"state '{state}': start it at {self._s.demo_base_url}/loadgen/",
        )

    async def _flagd_ui(self) -> CheckResult:
        body, problem = await self._get_json(f"{self._s.demo_base_url}/feature/api/read")
        if body is None or "flags" not in body:
            return CheckResult(
                "flag api",
                "warn",
                f"{problem or 'no flags in response'} (Teja: confirm the working flag API URL)",
            )
        return CheckResult("flag api", "ok", f"{len(body['flags'])} flags readable")

    async def _prometheus_ready(self) -> CheckResult:
        url = f"{self._s.prometheus_url}/-/ready"
        response, error = await self._get(url)
        if response is None:
            return CheckResult("prometheus", "fail", f"cannot reach {url} ({error})", True)
        ok = response.status_code == 200
        return CheckResult(
            "prometheus", "ok" if ok else "fail", f"{url} -> HTTP {response.status_code}", True
        )

    async def _prom_query(self, query: str) -> tuple[list[dict] | None, str]:
        body, problem = await self._get_json(
            f"{self._s.prometheus_url}/api/v1/query", params={"query": query}
        )
        if body is None:
            return None, problem
        try:
            return body["data"]["result"], ""
        except (KeyError, TypeError):
            return None, "unexpected Prometheus response"

    async def _prometheus_services(self) -> CheckResult:
        result, problem = await self._prom_query(
            f"count by ({SERVICE_LABEL}) ({SPAN_CALLS_METRIC})"
        )
        if result is None:
            return CheckResult("metrics per service", "fail", problem)
        seen = {row["metric"].get(SERVICE_LABEL, "") for row in result} - {""}
        if not seen:
            return CheckResult(
                "metrics per service",
                "warn",
                f"no '{SPAN_CALLS_METRIC}' series yet; wait a few minutes after start",
            )
        missing, extra = _compare(seen, self._expected)
        detail = f"{len(seen)} services with span metrics"
        if missing:
            return CheckResult(
                "metrics per service", "warn", f"{detail}; missing: {', '.join(missing)}"
            )
        return CheckResult(
            "metrics per service", "ok", f"{detail}; not in catalogue: {', '.join(extra) or 'none'}"
        )

    async def _prometheus_traffic(self) -> CheckResult:
        result, problem = await self._prom_query(f"sum(rate({SPAN_CALLS_METRIC}[5m]))")
        if result is None:
            return CheckResult("traffic", "fail", problem)
        try:
            rate = float(result[0]["value"][1]) if result else 0.0
        except (KeyError, IndexError, ValueError, TypeError):
            return CheckResult("traffic", "fail", "unexpected Prometheus response")
        if rate > 0:
            return CheckResult("traffic", "ok", f"{rate:.1f} spans/s over the last 5 min")
        return CheckResult(
            "traffic", "warn", "no traffic in the last 5 min; is the load generator running?"
        )

    async def _jaeger_services(self) -> CheckResult:
        url = f"{self._s.jaeger_url}/api/services"
        body, problem = await self._get_json(url)
        if body is None:
            return CheckResult("jaeger", "fail", problem, True)
        seen = set(body.get("data") or [])
        missing, extra = _compare(seen, self._expected)
        detail = f"{len(seen)} services in traces"
        if missing:
            return CheckResult("jaeger", "warn", f"{detail}; missing: {', '.join(missing)}", True)
        return CheckResult(
            "jaeger", "ok", f"{detail}; not in catalogue: {', '.join(extra) or 'none'}", True
        )

    async def _opensearch_logs(self) -> CheckResult:
        if not self._s.opensearch_url:
            return CheckResult("logs (opensearch)", "skip", "RCA_OPENSEARCH_URL not set (optional)")
        body, problem = await self._get_json(f"{self._s.opensearch_url}/otel-logs*/_count")
        if body is None:
            return CheckResult("logs (opensearch)", "warn", problem)
        count = int(body.get("count", 0))
        status: Status = "ok" if count > 0 else "warn"
        return CheckResult("logs (opensearch)", status, f"{count} log documents")


def format_report(report: DoctorReport) -> str:
    """Plain-text table for the terminal."""
    labels = {"ok": " OK ", "warn": "WARN", "fail": "FAIL", "skip": "SKIP"}
    lines = [f"[{labels[r.status]}] {r.name:<22} {r.detail}" for r in report.results]
    lines.append("")
    lines.append(
        "RESULT: connection OK"
        if report.ok
        else "RESULT: FIX THE FAILED CHECKS BEFORE RUNNING EXPERIMENTS"
    )
    return "\n".join(lines)


async def run_checks(
    settings: Settings, transport: httpx.AsyncBaseTransport | None = None
) -> DoctorReport:
    """Run all checks. ``transport`` lets tests replace the network."""
    async with httpx.AsyncClient(
        timeout=settings.dependency_timeout_seconds, transport=transport
    ) as client:
        return await DemoDoctor(settings, client, expected_trace_services()).run()


def main(
    argv: Sequence[str] | None = None,
    settings: Settings | None = None,
    transport: httpx.AsyncBaseTransport | None = None,
) -> int:
    parser = argparse.ArgumentParser(
        prog="doctor", description="Check the OpenTelemetry Demo connection."
    )
    parser.add_argument("--json", action="store_true", help="print JSON instead of a table")
    args = parser.parse_args(argv)

    report = asyncio.run(run_checks(settings or get_settings(), transport))
    print(json.dumps(report.to_dict(), indent=2) if args.json else format_report(report))
    return 0 if report.ok else 1


if __name__ == "__main__":
    sys.exit(main())
