"""Check run folders (the pilot runs) and repair what can be repaired.

    python -m app.telemetry.audit_runs --expected 20            # report only
    python -m app.telemetry.audit_runs --expected 20 --repair   # re-export missing/empty files

A run passes only if ``load_run`` can read it. ``FAIL`` means the run cannot be used; ``WARN``
means it loads but looks suspicious (for example traces with missing parent spans).
Repair re-runs the exporters for the window in ``meta.json`` and writes only the files that
failed; files that passed are never touched. ``meta.json``, ``changes.csv`` and ``label.json``
belong to Pavan and Teja: a run that needs them is reported, not repaired.
"""

import argparse
import csv
import json
import logging
import sys
from collections.abc import Sequence
from dataclasses import dataclass, field
from datetime import timedelta
from pathlib import Path

import httpx

from app.core.config import get_settings
from app.runner.run_folder import RunFolder
from app.telemetry import queries as q
from app.telemetry.base import ExportError, TelemetryExporter
from app.telemetry.factory import EXPORT_TIMEOUT_SECONDS, LogsSource, build_exporters
from app.telemetry.run_loader import (
    RunLoadError,
    list_run_ids,
    read_changes,
    read_logs,
    read_meta,
    read_metrics,
    read_spans,
)

logger = logging.getLogger(__name__)

FAIL = "FAIL"
WARN = "WARN"

# Soft thresholds (the light demo stack has fewer services than the full one).
MIN_METRIC_SERVICES = 10
MIN_TRACE_SERVICES = 5
MIN_LOG_SERVICES = 5
MAX_ORPHAN_SPAN_RATIO = 0.2  # spans whose parent is missing: a sign of lost spans
WINDOW_SLACK = timedelta(seconds=q.STEP_SECONDS)

# file name in a Problem -> exporter name that can recreate it
REPAIRABLE = {RunFolder.METRICS: "metrics", RunFolder.TRACES: "traces", RunFolder.LOGS: "logs"}


@dataclass(frozen=True)
class Problem:
    """One finding about one file of a run."""

    level: str
    file: str
    message: str


@dataclass
class RunReport:
    """All findings for one run folder."""

    run_id: str
    problems: list[Problem] = field(default_factory=list)
    log_status: str = ""

    @property
    def fails(self) -> list[Problem]:
        return [p for p in self.problems if p.level == FAIL]

    @property
    def warnings(self) -> list[Problem]:
        return [p for p in self.problems if p.level == WARN]

    @property
    def ok(self) -> bool:
        return not self.fails


def _file_problem(path: Path, name: str) -> Problem | None:
    if not path.is_file():
        return Problem(FAIL, name, "file is missing")
    if path.stat().st_size == 0:
        return Problem(FAIL, name, "file is empty")
    return None


def audit_run(folder: RunFolder, catalogue: set[str]) -> RunReport:
    """Inspect one run folder; never raises for bad data, it reports it."""
    report = RunReport(folder.run_id)
    add = report.problems.append

    meta = None
    if problem := _file_problem(folder.meta_path, RunFolder.META):
        add(problem)
    else:
        try:
            meta = read_meta(folder)
            if meta.window_end <= meta.window_start:
                add(Problem(FAIL, RunFolder.META, "window_end is not after window_start"))
        except RunLoadError as exc:
            add(Problem(FAIL, RunFolder.META, str(exc)))

    _check_label(folder, add)
    _check_changes(folder, add)
    _check_metrics(folder, meta, catalogue, add)
    _check_traces(folder, add)
    _check_logs(folder, add)
    return report


def _check_label(folder: RunFolder, add) -> None:
    if problem := _file_problem(folder.label_path, RunFolder.LABEL):
        add(problem)
        return
    try:
        label = json.loads(folder.label_path.read_text(encoding="utf-8"))
    except ValueError as exc:
        add(Problem(FAIL, RunFolder.LABEL, f"not valid JSON: {exc}"))
        return
    if not isinstance(label, dict) or not label:
        add(Problem(FAIL, RunFolder.LABEL, "expected a non-empty JSON object"))


def _check_changes(folder: RunFolder, add) -> None:
    if problem := _file_problem(folder.changes_path, RunFolder.CHANGES):
        add(problem)
        return
    try:
        changes = read_changes(folder.changes_path)
    except RunLoadError as exc:
        add(Problem(FAIL, RunFolder.CHANGES, str(exc)))
        return
    if changes.empty:
        add(Problem(WARN, RunFolder.CHANGES, "header only: no change events in this run"))


def _check_metrics(folder: RunFolder, meta, catalogue: set[str], add) -> None:
    name = RunFolder.METRICS
    if problem := _file_problem(folder.metrics_path, name):
        add(problem)
        return
    try:
        metrics = read_metrics(folder.metrics_path)
    except RunLoadError as exc:
        add(Problem(FAIL, name, str(exc)))
        return
    if metrics.empty:
        add(Problem(FAIL, name, "header only: no rows"))
        return
    if unknown := sorted(set(metrics["service"]) - catalogue):
        add(Problem(FAIL, name, f"services not in services.json: {unknown}"))
    if (count := metrics["service"].nunique()) < MIN_METRIC_SERVICES:
        add(Problem(WARN, name, f"only {count} services have metrics"))
    if missing := sorted(set(q.METRIC_QUERIES) - set(metrics["metric"])):
        add(Problem(WARN, name, f"metrics absent from the file: {missing}"))
    if meta is not None:
        early = metrics["time"] < meta.window_start - WINDOW_SLACK
        late = metrics["time"] > meta.window_end + WINDOW_SLACK
        if (outside := int((early | late).sum())) > 0:
            add(Problem(WARN, name, f"{outside} rows lie outside the run window"))


def _check_traces(folder: RunFolder, add) -> None:
    name = RunFolder.TRACES
    if problem := _file_problem(folder.traces_path, name):
        add(problem)
        return
    try:
        spans = read_spans(folder.traces_path)
    except RunLoadError as exc:
        add(Problem(FAIL, name, str(exc)))
        return
    if spans.empty:
        add(Problem(FAIL, name, "no spans in the file"))
        return
    if (count := spans["service"].nunique()) < MIN_TRACE_SERVICES:
        add(Problem(WARN, name, f"spans come from only {count} services; export may be partial"))
    has_parent = spans["parent_span_id"].notna()
    orphans = has_parent & ~spans["parent_span_id"].isin(spans["span_id"])
    if (ratio := float(orphans.sum()) / len(spans)) > MAX_ORPHAN_SPAN_RATIO:
        add(Problem(WARN, name, f"{ratio:.0%} of spans have a missing parent (lost spans?)"))


def _check_logs(folder: RunFolder, add) -> None:
    name = RunFolder.LOGS
    if not folder.logs_dir.is_dir() or not any(folder.logs_dir.iterdir()):
        add(Problem(FAIL, name, "folder is missing or has no files"))
        return
    try:
        logs = read_logs(folder.logs_dir)
    except RunLoadError as exc:
        add(Problem(FAIL, name, str(exc)))
        return
    if logs.empty:
        add(Problem(FAIL, name, "all log files are empty"))
        return
    if (count := logs["service"].nunique()) < MIN_LOG_SERVICES:
        add(Problem(WARN, name, f"logs come from only {count} services"))
    if (unassigned := int((logs["service"] == "unknown").sum())) > 0:
        add(
            Problem(
                WARN, name, f"{unassigned} lines have no service name (check LOG_SERVICE_FIELDS)"
            )
        )


def read_run_log(runs_dir: Path) -> dict[str, dict[str, str]]:
    """``runs/run_log.csv`` as ``run_id -> last row`` (empty if the file does not exist)."""
    path = runs_dir / "run_log.csv"
    if not path.is_file():
        return {}
    with path.open(newline="", encoding="utf-8") as handle:
        return {row["run_id"]: row for row in csv.DictReader(handle)}


@dataclass
class AuditResult:
    """Reports for all run folders plus how many were expected."""

    reports: list[RunReport]
    expected: int | None = None

    @property
    def ok_count(self) -> int:
        return sum(report.ok for report in self.reports)

    @property
    def passed(self) -> bool:
        enough = self.expected is None or len(self.reports) >= self.expected
        return enough and all(report.ok for report in self.reports)


def audit_runs(runs_dir: Path, catalogue: set[str], expected: int | None = None) -> AuditResult:
    """Audit every ``R####`` folder in ``runs_dir`` and attach the run-log status."""
    run_log = read_run_log(runs_dir)
    reports = []
    for run_id in list_run_ids(runs_dir):
        report = audit_run(RunFolder(runs_dir, run_id), catalogue)
        row = run_log.get(run_id)
        if row:
            report.log_status = row["status"] + (f": {row['reason']}" if row.get("reason") else "")
        reports.append(report)
    return AuditResult(reports, expected)


def repair_run(
    folder: RunFolder, report: RunReport, exporters: Sequence[TelemetryExporter]
) -> list[str]:
    """Re-export the failed metrics/traces/logs of one run; return what happened.

    Needs a valid ``meta.json`` (it holds the exact window). Files that passed are not touched.
    """
    wanted = {REPAIRABLE[p.file] for p in report.fails if p.file in REPAIRABLE}
    if not wanted:
        return []
    if any(p.file == RunFolder.META for p in report.fails):
        return [
            f"{folder.run_id}: no valid meta.json, so the window is unknown: re-run this run id"
        ]
    meta = read_meta(folder)
    messages = []
    for exporter in exporters:
        if exporter.name not in wanted:
            continue
        try:
            count = exporter.export(meta.window_start, meta.window_end, folder.root)
            messages.append(f"{folder.run_id}: re-exported {exporter.name} ({count})")
        except ExportError as exc:
            messages.append(f"{folder.run_id}: could not re-export {exporter.name}: {exc}")
    return messages


def format_result(result: AuditResult, *, verbose: bool = False) -> str:
    """Human-readable table: one line per run, problems indented below it."""
    lines = []
    for report in result.reports:
        status = "OK  " if report.ok else "FAIL"
        note = f"  ({len(report.warnings)} warning(s))" if report.ok and report.warnings else ""
        log = f"  [run_log: {report.log_status}]" if report.log_status and not report.ok else ""
        lines.append(f"{report.run_id}  {status}{note}{log}".rstrip())
        shown = report.problems if verbose or not report.ok else []
        lines.extend(f"    {p.level} {p.file}: {p.message}" for p in shown)
    total = len(result.reports)
    lines.append(
        f"\n{result.ok_count} of {total} run folders are OK, {total - result.ok_count} FAIL"
    )
    if result.expected is not None and total < result.expected:
        lines.append(f"Expected {result.expected} runs but found {total} folders.")
    return "\n".join(lines)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Audit (and repair) run folders.")
    parser.add_argument("--runs-dir", type=Path, help="default: RCA_RUNS_DIR / runs/")
    parser.add_argument("--expected", type=int, help="number of runs there should be, e.g. 20")
    parser.add_argument("--repair", action="store_true", help="re-export failed files")
    parser.add_argument("--logs-source", choices=["auto", "opensearch", "docker"], default="auto")
    parser.add_argument("--verbose", action="store_true", help="also list warnings of OK runs")
    return parser


def main(argv: list[str] | None = None, *, transport: httpx.BaseTransport | None = None) -> int:
    """CLI entry point; exit code 0 only if every expected run is OK."""
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    args = build_parser().parse_args(argv)
    settings = get_settings()
    runs_dir = args.runs_dir or settings.runs_dir
    catalogue = set(q.catalogue_service_names())

    result = audit_runs(runs_dir, catalogue, args.expected)
    print(format_result(result, verbose=args.verbose))
    if args.repair and (broken := [r for r in result.reports if not r.ok]):
        with httpx.Client(timeout=EXPORT_TIMEOUT_SECONDS, transport=transport) as client:
            source: LogsSource = args.logs_source
            exporters = build_exporters(settings, client, logs_source=source)
            print("\nRepairing...")
            for report in broken:
                for message in repair_run(RunFolder(runs_dir, report.run_id), report, exporters):
                    print(f"  {message}")
        result = audit_runs(runs_dir, catalogue, args.expected)
        print("\nAfter repair:\n" + format_result(result, verbose=args.verbose))
    return 0 if result.passed else 1


if __name__ == "__main__":
    sys.exit(main())
