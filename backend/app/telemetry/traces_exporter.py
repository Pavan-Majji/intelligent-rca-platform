"""Jaeger traces exporter: writes ``traces.json`` (one deduplicated file per run)."""

import hashlib
import json
import logging
from datetime import datetime
from pathlib import Path

import httpx

from app.telemetry import queries as q
from app.telemetry._http import request_json, require_utc_window, to_utc_iso, window_label
from app.telemetry.base import ExportError, TelemetryExporter

logger = logging.getLogger(__name__)

TRACES_FILE = "traces.json"  # must equal RunFolder.TRACES (checked by a test)


def _entry_key(entry: dict) -> str:
    """Identity of one saved entry, used to drop exact repeats across service queries.

    A Jaeger v1 trace is one entry per trace ID. In the v3 (OTLP) shape one trace has several
    entries (one per service), so keying by trace ID would silently drop spans; those entries
    are identified by their content instead.
    """
    if entry.get("traceID"):
        return f"id:{entry['traceID']}"
    canonical = json.dumps(entry, sort_keys=True)
    return "content:" + hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def _trace_ids(entry: dict) -> set[str]:
    """Trace IDs found in one entry (v1 ``traceID`` or OTLP span ``traceId`` values)."""
    if entry.get("traceID"):
        return {entry["traceID"]}
    return {
        span["traceId"]
        for scope in entry.get("scopeSpans") or []
        for span in scope.get("spans") or []
        if span.get("traceId")
    }


class JaegerTracesExporter(TelemetryExporter):
    """Fetches the traces of every service in the window and saves each trace once.

    Jaeger keeps traces in memory only (at most 25,000), so call this right after the window.
    """

    name = "traces"

    def __init__(self, client: httpx.Client, base_url: str, *, limit: int = q.JAEGER_TRACES_LIMIT):
        self._client = client
        self._base_url = base_url.rstrip("/")
        self._limit = limit
        #: Services whose result hit the limit in the last export (their traces may be cut).
        self.truncated_services: list[str] = []

    def export(self, start: datetime, end: datetime, out_dir: Path) -> int:
        """Save ``traces.json`` and return the trace count; raise if there are none."""
        require_utc_window(start, end)
        window = window_label(start, end)
        services = self._services(window)
        entries: dict[str, dict] = {}
        trace_ids: set[str] = set()
        self.truncated_services = []
        for service in services:
            found = self._traces_of(service, start, end, window)
            if len(found) >= self._limit:
                logger.warning("Service %s hit the trace limit (%d)", service, self._limit)
                self.truncated_services.append(service)
            for entry in found:
                entries.setdefault(_entry_key(entry), entry)
                trace_ids |= _trace_ids(entry)
        if not entries:
            raise ExportError(f"Jaeger returned 0 traces for window {window}.")
        trace_count = len(trace_ids) or len(entries)  # unknown shape: count entries
        document = {
            "window_start": to_utc_iso(start),
            "window_end": to_utc_iso(end),
            "services": services,
            "trace_count": trace_count,
            "traces": list(entries.values()),
        }
        out_dir.mkdir(parents=True, exist_ok=True)
        (out_dir / TRACES_FILE).write_text(json.dumps(document), encoding="utf-8")
        return trace_count

    def _services(self, window: str) -> list[str]:
        payload = request_json(
            self._client, "GET", f"{self._base_url}/api/v3/services", window=window
        )
        names = sorted(payload.get("services") or payload.get("data") or [])
        if not names:
            raise ExportError(f"Jaeger lists no services for window {window}.")
        return names

    def _traces_of(self, service: str, start: datetime, end: datetime, window: str) -> list[dict]:
        params = {
            "query.service_name": service,
            "query.start_time_min": start.strftime("%Y-%m-%dT%H:%M:%SZ"),
            "query.start_time_max": end.strftime("%Y-%m-%dT%H:%M:%SZ"),
            "query.search_depth": self._limit,
        }
        try:
            payload = request_json(
                self._client, "GET", f"{self._base_url}/api/v3/traces", window=window, params=params
            )
        except ExportError as exc:
            if "404 Not Found" in str(exc):
                return []
            raise
        return (
            (payload.get("result") or {}).get("resourceSpans")
            or payload.get("traces")
            or payload.get("data")
            or []
        )
