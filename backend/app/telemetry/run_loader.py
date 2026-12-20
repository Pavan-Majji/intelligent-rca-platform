"""Load one run folder (docs/contracts.md section 2) into pandas tables.

``load_run`` is the single entry point the feature code uses::

    run = load_run(Path("runs/R0001"))
    run.metrics  # time, service, metric, value
    run.spans    # trace_id, span_id, parent_span_id, service, operation, start_time, ...
    run.logs     # time, service, level, message, source
    run.changes  # time, service, change_type, old_version, new_version

Every ``time`` / ``start_time`` column is timezone-aware UTC. The ground-truth ``label`` is kept
apart from the tables on purpose: it must never become a feature (leakage rule, section 6).
"""

import json
import logging
import re
from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import pandas as pd
from pydantic import ValidationError

from app.domain.constants import RUN_ID_PATTERN
from app.faults.changes import CHANGES_COLUMNS
from app.runner.run_folder import RunFolder, RunMeta
from app.telemetry import queries as q
from app.telemetry.logs_exporter import lookup
from app.telemetry.metrics_exporter import COLUMNS as METRICS_COLUMNS

logger = logging.getLogger(__name__)

_RUN_ID_RE = re.compile(RUN_ID_PATTERN)

SPAN_COLUMNS = (
    "trace_id",
    "span_id",
    "parent_span_id",
    "service",
    "operation",
    "start_time",
    "duration_ms",
    "is_error",
)
LOG_COLUMNS = ("time", "service", "level", "message", "source")
CHANGE_COLUMNS = ("time", "service", "change_type", "old_version", "new_version")

_LEVEL_WORDS = re.compile(r"\b(FATAL|CRITICAL|ERROR|ERR|WARNING|WARN|INFO|DEBUG|TRACE)\b", re.I)
_LEVEL_ALIASES = {"FATAL": "ERROR", "CRITICAL": "ERROR", "ERR": "ERROR", "WARNING": "WARN"}
_DOCKER_LINE = re.compile(r"^(\d{4}-\d{2}-\d{2}T\S+)\s?(.*)$")


class RunLoadError(RuntimeError):
    """A run folder cannot be loaded; the message names the folder and the file."""


@dataclass(frozen=True)
class LoadedRun:
    """All tables of one run. ``label`` is ground truth and must not be used as a feature."""

    run_id: str
    meta: RunMeta
    metrics: pd.DataFrame
    spans: pd.DataFrame
    logs: pd.DataFrame
    changes: pd.DataFrame
    label: dict[str, Any]


def list_run_ids(runs_dir: Path) -> list[str]:
    """Run IDs (``R0001``...) of the sub-folders of ``runs_dir``, sorted; other entries ignored."""
    if not runs_dir.is_dir():
        return []
    return sorted(p.name for p in runs_dir.iterdir() if p.is_dir() and _RUN_ID_RE.fullmatch(p.name))


def load_run(run_dir: Path | str, *, require_complete: bool = True) -> LoadedRun:
    """Read a run folder into tables; raise ``RunLoadError`` naming the file that is wrong."""
    run_dir = Path(run_dir)
    folder = RunFolder(run_dir.parent, run_dir.name)
    if require_complete and (missing := folder.missing_files()):
        raise RunLoadError(f"{run_dir}: missing or empty: {', '.join(missing)}")
    return LoadedRun(
        run_id=folder.run_id,
        meta=read_meta(folder),
        metrics=read_metrics(folder.metrics_path),
        spans=read_spans(folder.traces_path),
        logs=read_logs(folder.logs_dir),
        changes=read_changes(folder.changes_path),
        label=_load_json(folder.label_path),
    )


# ---- small helpers ---------------------------------------------------------------------


def _load_json(path: Path) -> Any:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise RunLoadError(f"{path}: cannot read JSON: {exc}") from exc


def read_meta(folder: RunFolder) -> RunMeta:
    """Read and validate ``meta.json``."""
    try:
        meta = RunMeta.model_validate(_load_json(folder.meta_path))
    except ValidationError as exc:
        raise RunLoadError(f"{folder.meta_path}: invalid meta.json: {exc}") from exc
    if meta.run_id != folder.run_id:
        raise RunLoadError(f"{folder.meta_path}: run_id {meta.run_id} != folder {folder.run_id}")
    return meta


def _read_csv(path: Path, columns: tuple[str, ...]) -> pd.DataFrame:
    """Read a CSV whose header must equal ``columns`` exactly; everything as text first."""
    try:
        frame = pd.read_csv(path, dtype=str, keep_default_na=False, encoding="utf-8")
    except (OSError, ValueError, pd.errors.ParserError) as exc:
        raise RunLoadError(f"{path}: cannot read CSV: {exc}") from exc
    if tuple(frame.columns) != columns:
        raise RunLoadError(f"{path}: columns {list(frame.columns)} != expected {list(columns)}")
    return frame


def _to_utc(values: Any, path: Path | str, column: str) -> pd.Series:
    """Parse ISO 8601 text into UTC datetimes; fail loudly on text that is not a time."""
    parsed = pd.to_datetime(values, utc=True, errors="coerce", format="ISO8601")
    bad = parsed.isna() & pd.Series(values, index=parsed.index).astype(bool)
    if bad.any():
        sample = pd.Series(values, index=parsed.index)[bad].iloc[0]
        raise RunLoadError(
            f"{path}: {int(bad.sum())} unreadable '{column}' values, e.g. {sample!r}"
        )
    return parsed


# ---- metrics and changes ---------------------------------------------------------------


def read_metrics(path: Path) -> pd.DataFrame:
    """Read ``metrics.csv`` into ``time, service, metric, value`` (numeric, UTC)."""
    frame = _read_csv(path, METRICS_COLUMNS)
    frame["time"] = _to_utc(frame["time"], path, "time")
    numeric = pd.to_numeric(frame["value"], errors="coerce")
    if numeric.isna().any():
        raise RunLoadError(f"{path}: {int(numeric.isna().sum())} non-numeric 'value' cells")
    frame["value"] = numeric.astype("float64")
    return frame[list(METRICS_COLUMNS)].reset_index(drop=True)


def read_changes(path: Path) -> pd.DataFrame:
    """Read ``changes.csv`` into ``time, service, change_type, old_version, new_version``."""
    frame = _read_csv(path, CHANGES_COLUMNS)
    frame["time"] = _to_utc(frame["timestamp"], path, "timestamp")
    return frame[list(CHANGE_COLUMNS)].reset_index(drop=True)


# ---- traces ----------------------------------------------------------------------------


def _attr_value(value: Any) -> Any:
    """Unwrap an OTLP attribute value such as ``{"stringValue": "cart"}``."""
    if isinstance(value, dict):
        return next(iter(value.values()), None)
    return value


def _service_of_resource(resource: dict[str, Any]) -> str:
    for attribute in resource.get("attributes") or []:
        if attribute.get("key") == "service.name":
            return str(_attr_value(attribute.get("value")))
    return ""


def _is_error_status(status: Any) -> bool:
    code = status.get("code") if isinstance(status, dict) else status
    return code in (2, "2", "STATUS_CODE_ERROR", "ERROR")


def _otlp_spans(entry: dict[str, Any]) -> Iterator[dict[str, Any]]:
    """Spans of a Jaeger v3 (OTLP-style) entry: one service's spans inside a trace."""
    service = _service_of_resource(entry.get("resource") or {})
    for scope in entry.get("scopeSpans") or []:
        for span in scope.get("spans") or []:
            start_ns = int(span.get("startTimeUnixNano") or 0)
            end_ns = int(span.get("endTimeUnixNano") or start_ns)
            yield {
                "trace_id": span.get("traceId", ""),
                "span_id": span.get("spanId", ""),
                "parent_span_id": span.get("parentSpanId") or None,
                "service": service,
                "operation": span.get("name", ""),
                "start_ns": start_ns,
                "duration_ms": (end_ns - start_ns) / 1e6,
                "is_error": _is_error_status(span.get("status")),
            }


def _v1_spans(trace: dict[str, Any]) -> Iterator[dict[str, Any]]:
    """Spans of a Jaeger v1 trace (``spans`` + ``processes``); times are microseconds."""
    processes = trace.get("processes") or {}
    for span in trace.get("spans") or []:
        parents = [r for r in span.get("references") or [] if r.get("refType") == "CHILD_OF"]
        tags = {t.get("key"): t.get("value") for t in span.get("tags") or []}
        process = processes.get(span.get("processID"), {})
        yield {
            "trace_id": span.get("traceID") or trace.get("traceID", ""),
            "span_id": span.get("spanID", ""),
            "parent_span_id": parents[0].get("spanID") if parents else None,
            "service": process.get("serviceName", ""),
            "operation": span.get("operationName", ""),
            "start_ns": int(span.get("startTime") or 0) * 1000,
            "duration_ms": float(span.get("duration") or 0) / 1000,
            "is_error": tags.get("error") in (True, "true")
            or tags.get("otel.status_code") == "ERROR",
        }


def read_spans(path: Path) -> pd.DataFrame:
    """Flatten ``traces.json`` (Jaeger v1 or v3 shape) into one row per span, deduplicated."""
    document = _load_json(path)
    entries = document.get("traces") if isinstance(document, dict) else None
    if not isinstance(entries, list):
        raise RunLoadError(f"{path}: expected an object with a 'traces' list")
    rows: list[dict[str, Any]] = []
    for entry in entries:
        # v1 entries carry "spans"; v3 entries carry "scopeSpans". Anything else is skipped.
        reader = _v1_spans if "spans" in entry else _otlp_spans
        rows.extend(reader(entry))
    if entries and not rows:
        raise RunLoadError(f"{path}: {len(entries)} trace entries but no readable spans")
    frame = pd.DataFrame(rows, columns=[*SPAN_COLUMNS[:5], "start_ns", *SPAN_COLUMNS[6:]])
    frame = frame.drop_duplicates(subset=["trace_id", "span_id"], keep="first")
    frame["is_error"] = frame["is_error"].astype(bool)
    frame["start_time"] = pd.to_datetime(frame["start_ns"].astype("int64"), unit="ns", utc=True)
    return frame[list(SPAN_COLUMNS)].reset_index(drop=True)


# ---- logs ------------------------------------------------------------------------------


def _normalise_level(text: str | None) -> str:
    match = _LEVEL_WORDS.search(text or "")
    if not match:
        return "UNKNOWN"
    word = match.group(1).upper()
    return _LEVEL_ALIASES.get(word, word)


def _first_text(document: dict[str, Any], paths: tuple[str, ...]) -> str:
    for path in paths:
        value = lookup(document, path)
        if value not in (None, ""):
            return str(value)
    return ""


def _jsonl_rows(path: Path, service: str) -> Iterator[dict[str, Any]]:
    with path.open(encoding="utf-8") as handle:
        for number, line in enumerate(handle, start=1):
            if not line.strip():
                continue
            try:
                document = json.loads(line)
            except ValueError as exc:
                raise RunLoadError(f"{path}:{number}: invalid JSON line: {exc}") from exc
            message = _first_text(document, q.LOG_MESSAGE_FIELDS)
            level_text = _first_text(document, q.LOG_LEVEL_FIELDS)
            yield {
                "time": lookup(document, q.LOG_TIME_FIELD) or "",
                "service": service,
                "level": _normalise_level(level_text or message),
                "message": message,
                "source": "opensearch",
            }


def _docker_rows(path: Path, service: str) -> Iterator[dict[str, Any]]:
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        match = _DOCKER_LINE.match(line)
        stamp, message = (match.group(1), match.group(2)) if match else ("", line)
        yield {
            "time": stamp,
            "service": service,
            "level": _normalise_level(message),
            "message": message,
            "source": "docker",
        }


def read_logs(logs_dir: Path) -> pd.DataFrame:
    """Read ``logs/*.jsonl`` (OpenSearch) and ``logs/*.log`` (docker) into one table."""
    rows: list[dict[str, Any]] = []
    for path in sorted(logs_dir.iterdir()) if logs_dir.is_dir() else []:
        if path.suffix == ".jsonl":
            rows.extend(_jsonl_rows(path, path.stem))
        elif path.suffix == ".log":
            rows.extend(_docker_rows(path, path.stem))
    frame = pd.DataFrame(rows, columns=list(LOG_COLUMNS))
    frame["time"] = pd.to_datetime(frame["time"], utc=True, errors="coerce", format="ISO8601")
    if frame["time"].isna().any():
        logger.warning(
            "%s: %d log lines have no readable time", logs_dir, frame["time"].isna().sum()
        )
    return frame.reset_index(drop=True)
