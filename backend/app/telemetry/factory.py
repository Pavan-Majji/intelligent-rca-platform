"""Builds the exporters the runner calls for one window.

Runner usage (Pavan)::

    from app.telemetry.base import run_exporters
    from app.telemetry.factory import build_exporters, export_client

    with export_client() as client:
        exporters = build_exporters(settings, client)
        counts = run_exporters(exporters, window_start, window_end, folder.root)
    # counts == {"metrics": 1234, "traces": 87, "logs": 4021}; ExportError if any is zero
"""

from collections.abc import Mapping
from typing import Literal

import httpx

from app.core.config import Settings
from app.telemetry import queries as q
from app.telemetry.base import TelemetryExporter
from app.telemetry.logs_exporter import DockerLogsExporter, OpenSearchLogsExporter
from app.telemetry.metrics_exporter import PrometheusMetricsExporter
from app.telemetry.traces_exporter import JaegerTracesExporter

EXPORT_TIMEOUT_SECONDS = 30.0  # exports are bigger than the doctor's quick checks

LogsSource = Literal["auto", "opensearch", "docker"]


def export_client() -> httpx.Client:
    """HTTP client with an explicit timeout for exports."""
    return httpx.Client(timeout=EXPORT_TIMEOUT_SECONDS)


def build_exporters(
    settings: Settings,
    client: httpx.Client,
    *,
    logs_source: LogsSource = "auto",
    metric_queries: Mapping[str, str] | None = None,
) -> list[TelemetryExporter]:
    """Return the metrics, traces and logs exporters, in that order.

    ``logs_source="auto"`` uses OpenSearch when ``RCA_OPENSEARCH_URL`` is set, otherwise
    ``docker logs``.
    """
    queries = dict(q.METRIC_QUERIES if metric_queries is None else metric_queries)
    return [
        PrometheusMetricsExporter(client, settings.prometheus_url, queries),
        JaegerTracesExporter(client, settings.jaeger_url),
        _logs_exporter(settings, client, logs_source),
    ]


def _logs_exporter(
    settings: Settings, client: httpx.Client, logs_source: LogsSource
) -> TelemetryExporter:
    use_opensearch = logs_source == "opensearch" or (
        logs_source == "auto" and settings.opensearch_url is not None
    )
    if not use_opensearch:
        return DockerLogsExporter(q.catalogue_service_names())
    if settings.opensearch_url is None:
        raise ValueError(
            "logs_source='opensearch' needs RCA_OPENSEARCH_URL "
            "(find the port with: docker compose port opensearch 9200)."
        )
    return OpenSearchLogsExporter(client, settings.opensearch_url)
