"""Small helpers shared by the exporters: UTC times and HTTP calls with clear errors."""

from datetime import UTC, datetime
from typing import Any

import httpx

from app.telemetry.base import ExportError


def to_utc_iso(moment: datetime) -> str:
    """Format an aware datetime as ``2026-12-23T10:15:00Z``."""
    return moment.astimezone(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


def window_label(start: datetime, end: datetime) -> str:
    """Text used in every error message so a failure names the exact window."""
    return f"{to_utc_iso(start)} - {to_utc_iso(end)}"


def require_utc_window(start: datetime, end: datetime) -> None:
    """Reject naive datetimes and empty windows (a naive time would be read as local time)."""
    for moment in (start, end):
        if moment.tzinfo is None or moment.utcoffset() is None:
            raise ValueError("Export window must use timezone-aware datetimes (UTC).")
    if end <= start:
        raise ValueError("Export window end must be after its start.")


def request_json(
    client: httpx.Client,
    method: str,
    url: str,
    *,
    window: str,
    params: dict[str, Any] | None = None,
    json_body: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Call ``url`` and return the JSON object; raise ``ExportError`` with URL and window."""
    try:
        response = client.request(method, url, params=params, json=json_body)
        response.raise_for_status()
        payload = response.json()
    except (httpx.HTTPError, ValueError) as exc:
        raise ExportError(f"{method} {url} failed for window {window}: {exc}") from exc
    if not isinstance(payload, dict):
        raise ExportError(f"{method} {url} returned unexpected JSON for window {window}.")
    return payload
