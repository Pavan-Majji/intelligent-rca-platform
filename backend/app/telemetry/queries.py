"""Queries and demo attribute names used by the exporters.

Every PromQL string, label name and log-field name lives here, so a rename in the
demo is a one-place change (team prompt, rule A.3). Names marked ``verify`` come from
the demo's own dashboards and must be checked against the running system with
``python -m app.telemetry.sample_export --discover`` (see ``docs/signals.md``).
"""

import json

from app.db.seed import SEED_DIR

# Label that identifies the service in spanmetrics series (verify).
SERVICE_LABEL = "service_name"
# Value of the status label for failed spans (verify the label name too).
STATUS_ERROR = "STATUS_CODE_ERROR"

# Application metrics arrive about every 60 s, so rates need windows of 2 minutes or more.
STEP_SECONDS = 60
RATE_WINDOW = "2m"

_CALLS = "traces_span_metrics_calls_total"
_BUCKET = "traces_span_metrics_duration_milliseconds_bucket"


def _quantile(quantile: float) -> str:
    return (
        f"histogram_quantile({quantile}, sum by (le, {SERVICE_LABEL}) "
        f"(rate({_BUCKET}[{RATE_WINDOW}])))"
    )


# metric name in metrics.csv -> PromQL. Every query must return one series per service.
# All names below are candidates until verified (verify).
METRIC_QUERIES: dict[str, str] = {
    "request_rate": f"sum by ({SERVICE_LABEL}) (rate({_CALLS}[{RATE_WINDOW}]))",
    "error_rate": (
        f'sum by ({SERVICE_LABEL}) (rate({_CALLS}{{status_code="{STATUS_ERROR}"}}[{RATE_WINDOW}]))'
    ),
    "latency_p50_ms": _quantile(0.50),
    "latency_p95_ms": _quantile(0.95),
    "latency_p99_ms": _quantile(0.99),
    "process_cpu": f"sum by ({SERVICE_LABEL}) (rate(process_cpu_seconds_total[{RATE_WINDOW}]))",
}

# Jaeger (through Envoy). Times are Unix microseconds (verify).
JAEGER_TRACES_LIMIT = 1000

# OpenSearch logs (verify index pattern, time field and service field with --discover).
OPENSEARCH_INDEX_PATTERN = "otel-logs-*"
LOG_TIME_FIELD = "@timestamp"
LOG_PAGE_SIZE = 1000
# Candidate paths of the service name inside a log document, tried in order (verify).
# Once --discover shows the real one, keep only that one.
LOG_SERVICE_FIELDS: tuple[str, ...] = (
    "resource.service.name",
    "resource.attributes.service.name",
    "service.name",
    "serviceName",
)
# Candidate paths of the message and severity inside a log document (verify with --discover).
LOG_MESSAGE_FIELDS: tuple[str, ...] = ("body", "message", "Body", "log")
LOG_LEVEL_FIELDS: tuple[str, ...] = ("severity.text", "severityText", "level", "severity")


def catalogue_service_names() -> list[str]:
    """All service names from ``services.json`` (containers are named like the services)."""
    payload = json.loads((SEED_DIR / "services.json").read_text(encoding="utf-8"))
    return [service["name"] for service in payload["services"]]
