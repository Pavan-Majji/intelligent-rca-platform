"""Prometheus metrics exporter: writes ``metrics.csv`` (time, service, metric, value)."""

import csv
import logging
import math
from collections.abc import Mapping
from datetime import UTC, datetime
from pathlib import Path

import httpx

from app.telemetry import queries as q
from app.telemetry._http import request_json, require_utc_window, to_utc_iso, window_label
from app.telemetry.base import ExportError, TelemetryExporter

logger = logging.getLogger(__name__)

METRICS_FILE = "metrics.csv"  # must equal RunFolder.METRICS (checked by a test)
COLUMNS = ("time", "service", "metric", "value")


class PrometheusMetricsExporter(TelemetryExporter):
    """Runs each configured PromQL query over the window and saves one long CSV."""

    name = "metrics"

    def __init__(
        self,
        client: httpx.Client,
        base_url: str,
        queries: Mapping[str, str],
        *,
        step_seconds: int = q.STEP_SECONDS,
    ) -> None:
        self._client = client
        self._base_url = base_url.rstrip("/")
        self._queries = dict(queries)
        self._step = step_seconds
        #: Metrics that returned no usable rows in the last export (often a wrong name).
        self.empty_queries: list[str] = []

    def export(self, start: datetime, end: datetime, out_dir: Path) -> int:
        """Save ``metrics.csv`` and return the row count; raise if there are no rows."""
        require_utc_window(start, end)
        window = window_label(start, end)
        rows: list[tuple[str, str, str, str]] = []
        self.empty_queries = []
        for metric, promql in self._queries.items():
            new_rows = self._rows_for(metric, promql, start, end, window)
            if not new_rows:
                logger.warning("Metric %s returned no rows for %s", metric, window)
                self.empty_queries.append(metric)
            rows.extend(new_rows)
        if not rows:
            raise ExportError(f"Prometheus returned 0 metric rows for window {window}.")
        rows.sort()
        out_dir.mkdir(parents=True, exist_ok=True)
        with (out_dir / METRICS_FILE).open("w", newline="", encoding="utf-8") as handle:
            writer = csv.writer(handle)
            writer.writerow(COLUMNS)
            writer.writerows(rows)
        return len(rows)

    def _rows_for(
        self, metric: str, promql: str, start: datetime, end: datetime, window: str
    ) -> list[tuple[str, str, str, str]]:
        rows: list[tuple[str, str, str, str]] = []
        skipped = 0
        for series in self._query_range(promql, start, end, window):
            service = series.get("metric", {}).get(q.SERVICE_LABEL)
            if not service:  # no service label: cannot be assigned to a candidate
                skipped += 1
                continue
            for timestamp, value in series.get("values", []):
                if not math.isfinite(float(value)):  # NaN from empty histograms
                    continue
                moment = datetime.fromtimestamp(float(timestamp), tz=UTC)
                rows.append((to_utc_iso(moment), service, metric, value))
        if skipped:
            logger.warning(
                "Metric %s: %d series had no '%s' label and were skipped",
                metric,
                skipped,
                q.SERVICE_LABEL,
            )
        return rows

    def _query_range(self, promql: str, start: datetime, end: datetime, window: str) -> list[dict]:
        params = {
            "query": promql,
            "start": start.timestamp(),
            "end": end.timestamp(),
            "step": self._step,
        }
        payload = request_json(
            self._client,
            "GET",
            f"{self._base_url}/api/v1/query_range",
            window=window,
            params=params,
        )
        if payload.get("status") != "success":
            raise ExportError(
                f"Prometheus rejected query {promql!r} for window {window}: {payload.get('error')}"
            )
        try:
            return payload["data"]["result"]
        except (KeyError, TypeError) as exc:
            raise ExportError(f"Prometheus reply has no data.result for window {window}.") from exc
