"""Hand-run export of one window, for samples and manual checks (not a run folder).

Uses exactly the exporter classes the runner calls, so a sample proves they work::

    python -m app.telemetry.sample_export --discover          # list the real names first
    python -m app.telemetry.sample_export --minutes 10        # export the last 10 minutes

Run it after at least 10 minutes of normal traffic with no fault active, and right after
the window ends (Jaeger keeps traces in memory only). The result goes to
``data/samples/<name>/`` with ``metrics.csv``, ``traces.json``, ``logs/`` and ``meta.json``.
"""

import argparse
import json
import logging
import sys
from datetime import UTC, datetime, timedelta
from pathlib import Path

import httpx

from app.core.config import REPO_ROOT, Settings, get_settings
from app.telemetry import queries as q
from app.telemetry._http import request_json, to_utc_iso
from app.telemetry.base import ExportError, run_exporters
from app.telemetry.factory import EXPORT_TIMEOUT_SECONDS, build_exporters
from app.telemetry.metrics_exporter import PrometheusMetricsExporter
from app.telemetry.traces_exporter import JaegerTracesExporter

logger = logging.getLogger(__name__)

DEFAULT_OUT_ROOT = REPO_ROOT / "data" / "samples"
DEMO_VERSION = "3.1.0"
_NAME_PREFIXES = ("traces_span_metrics", "http_server", "process_", "container_")


def parse_extra_queries(items: list[str]) -> dict[str, str]:
    """Turn repeated ``name=promql`` arguments into a dict."""
    extra: dict[str, str] = {}
    for item in items:
        name, separator, promql = item.partition("=")
        if not separator or not name.strip() or not promql.strip():
            raise SystemExit(f"--extra-query must look like name=promql, got: {item!r}")
        extra[name.strip()] = promql.strip()
    return extra


def discover(client: httpx.Client, settings: Settings) -> None:
    """Print what really exists so ``docs/signals.md`` and ``queries.py`` can be verified."""
    names = request_json(
        client, "GET", f"{settings.prometheus_url}/api/v1/label/__name__/values", window="now"
    )["data"]
    print(f"--- Prometheus: {len(names)} metric names (filtered) ---")
    print("\n".join(n for n in names if n.startswith(_NAME_PREFIXES) or "redis" in n))
    services = request_json(client, "GET", f"{settings.jaeger_url}/api/v3/services", window="now")
    svc_list = services.get("services") or services.get("data") or []
    print(f"--- Jaeger services ({len(svc_list)}) ---")
    print("\n".join(sorted(svc_list)))
    if not settings.opensearch_url:
        print("--- OpenSearch: RCA_OPENSEARCH_URL not set (logs would use docker logs) ---")
        return
    base = settings.opensearch_url.rstrip("/")
    indices = client.get(f"{base}/_cat/indices/otel-logs-*", params={"format": "json"}).json()
    print("--- OpenSearch indices ---")
    print("\n".join(sorted(item["index"] for item in indices)))
    sample = request_json(
        client,
        "POST",
        f"{base}/{q.OPENSEARCH_INDEX_PATTERN}/_search",
        window="now",
        json_body={"size": 1},
    )
    print("--- one sample log document (check the time and service fields) ---")
    print(json.dumps(sample["hits"]["hits"][:1], indent=2))


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Export one window of telemetry (sample).")
    parser.add_argument("--minutes", type=int, default=10, help="window length (default 10)")
    parser.add_argument("--end", help="window end, UTC, e.g. 2026-12-23T10:30:00Z (default now)")
    parser.add_argument("--name", help="output folder name (default normal_<end>)")
    parser.add_argument("--out-root", type=Path, default=DEFAULT_OUT_ROOT)
    parser.add_argument("--logs-source", choices=["auto", "opensearch", "docker"], default="auto")
    parser.add_argument("--extra-query", action="append", default=[], metavar="NAME=PROMQL")
    parser.add_argument("--note", default="", help="free text stored in meta.json")
    parser.add_argument("--discover", action="store_true", help="list real names and exit")
    parser.add_argument("--force", action="store_true", help="overwrite an existing folder")
    return parser


def _window(args: argparse.Namespace) -> tuple[datetime, datetime]:
    end = datetime.fromisoformat(args.end) if args.end else datetime.now(UTC).replace(microsecond=0)
    if end.tzinfo is None:
        raise SystemExit("--end must include a UTC offset, e.g. 2026-12-23T10:30:00Z")
    return end - timedelta(minutes=args.minutes), end


def main(argv: list[str] | None = None, *, transport: httpx.BaseTransport | None = None) -> int:
    """CLI entry point; ``transport`` lets tests replace the network."""
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    args = build_parser().parse_args(argv)
    settings = get_settings()
    start, end = _window(args)
    with httpx.Client(timeout=EXPORT_TIMEOUT_SECONDS, transport=transport) as client:
        if args.discover:
            discover(client, settings)
            return 0
        out_dir = args.out_root / (args.name or f"normal_{end.strftime('%Y%m%dT%H%M%SZ')}")
        if out_dir.exists() and not args.force:
            print(f"{out_dir} exists; use --force or another --name", file=sys.stderr)
            return 2
        queries = {**q.METRIC_QUERIES, **parse_extra_queries(args.extra_query)}
        exporters = build_exporters(
            settings, client, logs_source=args.logs_source, metric_queries=queries
        )
        meta: dict = {
            "kind": "sample",
            "status": "failed",
            "demo_version": DEMO_VERSION,
            "window_start": to_utc_iso(start),
            "window_end": to_utc_iso(end),
            "step_seconds": q.STEP_SECONDS,
            "logs_source": args.logs_source,
            "queries": queries,
            "note": args.note,
        }
        out_dir.mkdir(parents=True, exist_ok=True)
        try:
            meta["counts"] = run_exporters(exporters, start, end, out_dir)
            meta["status"] = "completed"
        except ExportError as exc:
            meta["error"] = str(exc)
            logger.error("Export failed: %s", exc)
        for exporter in exporters:
            if isinstance(exporter, PrometheusMetricsExporter):
                meta["empty_queries"] = exporter.empty_queries
            if isinstance(exporter, JaegerTracesExporter):
                meta["traces_truncated_services"] = exporter.truncated_services
        (out_dir / "meta.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
        print(
            json.dumps(
                {"out_dir": str(out_dir), "status": meta["status"], **meta.get("counts", {})}
            )
        )
        return 0 if meta["status"] == "completed" else 1


if __name__ == "__main__":
    sys.exit(main())
