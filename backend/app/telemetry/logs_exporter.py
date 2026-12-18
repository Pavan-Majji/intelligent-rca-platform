"""Log exporters: write per-service log files into ``logs/`` of the run folder.

Two sources (decision D2 in the integration guide): OpenSearch (structured, recommended for
the dataset) and ``docker logs`` (no setup, but rotated and plain text).
"""

import json
import logging
import re
import subprocess
from collections import Counter
from collections.abc import Callable, Iterator, Sequence
from contextlib import ExitStack
from datetime import datetime
from pathlib import Path
from typing import IO, Any

import httpx

from app.telemetry import queries as q
from app.telemetry._http import request_json, require_utc_window, to_utc_iso, window_label
from app.telemetry.base import ExportError, TelemetryExporter

logger = logging.getLogger(__name__)

LOGS_DIR = "logs"  # must equal RunFolder.LOGS (checked by a test)
UNKNOWN_SERVICE = "unknown"
_UNSAFE_CHARS = re.compile(r"[^A-Za-z0-9_.-]")


def safe_file_stem(service: str) -> str:
    """Turn a service name from log data into a harmless file name (no path tricks)."""
    return _UNSAFE_CHARS.sub("_", service).strip(".") or UNKNOWN_SERVICE


def lookup(document: dict[str, Any], path: str) -> Any:
    """Read ``a.b.c`` from a log document, as a flat key or as nested objects."""
    if path in document:
        return document[path]
    current: Any = document
    for part in path.split("."):
        if not isinstance(current, dict) or part not in current:
            return None
        current = current[part]
    return current


class OpenSearchLogsExporter(TelemetryExporter):
    """Scrolls through all log documents of the window and splits them by service."""

    name = "logs"

    def __init__(
        self,
        client: httpx.Client,
        base_url: str,
        *,
        index_pattern: str = q.OPENSEARCH_INDEX_PATTERN,
        time_field: str = q.LOG_TIME_FIELD,
        service_fields: Sequence[str] = q.LOG_SERVICE_FIELDS,
        page_size: int = q.LOG_PAGE_SIZE,
    ) -> None:
        self._client = client
        self._base_url = base_url.rstrip("/")
        self._index = index_pattern
        self._time_field = time_field
        self._service_fields = tuple(service_fields)
        self._page_size = page_size

    def export(self, start: datetime, end: datetime, out_dir: Path) -> int:
        """Save ``logs/<service>.jsonl`` files and return the number of log lines."""
        require_utc_window(start, end)
        window = window_label(start, end)
        log_dir = out_dir / LOGS_DIR
        log_dir.mkdir(parents=True, exist_ok=True)
        per_service: Counter[str] = Counter()
        with ExitStack() as stack:
            handles: dict[str, IO[str]] = {}
            for hits in self._pages(start, end, window):
                for hit in hits:
                    source = hit.get("_source", {})
                    stem = safe_file_stem(self._service_of(source))
                    if stem not in handles:
                        path = log_dir / f"{stem}.jsonl"
                        handles[stem] = stack.enter_context(path.open("w", encoding="utf-8"))
                    handles[stem].write(json.dumps(source, ensure_ascii=False) + "\n")
                    per_service[stem] += 1
        total = sum(per_service.values())
        if total == 0:
            raise ExportError(f"OpenSearch returned 0 log documents for window {window}.")
        if per_service[UNKNOWN_SERVICE]:
            logger.warning(
                "%d of %d log lines had no service name (check q.LOG_SERVICE_FIELDS)",
                per_service[UNKNOWN_SERVICE],
                total,
            )
        return total

    def _service_of(self, source: dict[str, Any]) -> str:
        for path in self._service_fields:
            value = lookup(source, path)
            if isinstance(value, str) and value:
                return value
        return UNKNOWN_SERVICE

    def _pages(self, start: datetime, end: datetime, window: str) -> Iterator[list[dict]]:
        """Yield pages of hits; always release the scroll context at the end."""
        body = {
            "size": self._page_size,
            "sort": [{self._time_field: "asc"}],
            "query": {
                "range": {self._time_field: {"gte": to_utc_iso(start), "lt": to_utc_iso(end)}}
            },
        }
        scroll_id: str | None = None
        try:
            reply = request_json(
                self._client,
                "POST",
                f"{self._base_url}/{self._index}/_search",
                window=window,
                params={"scroll": "1m"},
                json_body=body,
            )
            while True:
                scroll_id = reply.get("_scroll_id", scroll_id)
                hits = self._hits(reply, window)
                if not hits:
                    return
                yield hits
                reply = request_json(
                    self._client,
                    "POST",
                    f"{self._base_url}/_search/scroll",
                    window=window,
                    json_body={"scroll": "1m", "scroll_id": scroll_id},
                )
        finally:
            if scroll_id:
                self._clear_scroll(scroll_id)

    @staticmethod
    def _hits(reply: dict[str, Any], window: str) -> list[dict]:
        try:
            return reply["hits"]["hits"]
        except (KeyError, TypeError) as exc:
            raise ExportError(f"OpenSearch reply has no hits for window {window}.") from exc

    def _clear_scroll(self, scroll_id: str) -> None:
        try:
            self._client.request(
                "DELETE", f"{self._base_url}/_search/scroll", json={"scroll_id": scroll_id}
            )
        except httpx.HTTPError:
            logger.warning("Could not clear the OpenSearch scroll context")


class DockerLogsExporter(TelemetryExporter):
    """Fallback: ``docker logs --since --until`` for every container of the catalogue."""

    name = "logs"

    def __init__(
        self,
        services: Sequence[str],
        *,
        run: Callable[..., subprocess.CompletedProcess[str]] = subprocess.run,
        timeout_seconds: float = 60.0,
    ) -> None:
        self._services = tuple(services)
        self._run = run
        self._timeout = timeout_seconds

    def export(self, start: datetime, end: datetime, out_dir: Path) -> int:
        """Save ``logs/<service>.log`` files and return the number of log lines."""
        require_utc_window(start, end)
        log_dir = out_dir / LOGS_DIR
        log_dir.mkdir(parents=True, exist_ok=True)
        total = 0
        for service in self._services:
            lines = self._lines_of(service, start, end)
            if lines is None:
                continue
            (log_dir / f"{safe_file_stem(service)}.log").write_text(
                "\n".join(lines), encoding="utf-8"
            )
            total += len(lines)
        if total == 0:
            raise ExportError(f"docker logs returned 0 lines for {window_label(start, end)}.")
        return total

    def _lines_of(self, service: str, start: datetime, end: datetime) -> list[str] | None:
        command = [
            "docker", "logs", "--timestamps",
            "--since", to_utc_iso(start), "--until", to_utc_iso(end), service,
        ]  # fmt: skip
        try:
            done = self._run(
                command,
                check=False,
                capture_output=True,
                encoding="utf-8",
                errors="replace",
                timeout=self._timeout,
            )
        except (OSError, subprocess.TimeoutExpired) as exc:
            logger.warning("docker logs failed for %s: %s", service, exc)
            return None
        if done.returncode != 0:
            logger.warning("docker logs %s exited with code %s", service, done.returncode)
            return None
        text = f"{done.stdout}\n{done.stderr}"  # containers write errors to stderr
        return [line for line in text.splitlines() if line.strip()]
