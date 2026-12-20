"""Automated experiment runner for controlled fault-injection campaigns.

Usage::

    python -m app.runner.experiment_runner `
        --run-id R0001 --fault api_timeout --target payment --duration 300
"""

import argparse
import csv
import json
import logging
import subprocess
import sys
import time
from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

import httpx

from app.core.config import REPO_ROOT, Settings, get_settings
from app.domain.enums import FaultType
from app.faults.changes import ChangeEvent, ChangeLogger
from app.runner.run_folder import RunFolder, RunMeta
from app.telemetry.base import run_exporters
from app.telemetry.factory import EXPORT_TIMEOUT_SECONDS, build_exporters

logger = logging.getLogger(__name__)

RUN_LOG_HEADERS = (
    "run_id",
    "fault_type",
    "target_service",
    "window_start",
    "window_end",
    "status",
    "reason",
)


@dataclass(frozen=True)
class FaultWindow:
    """Exact UTC start and end timestamps returned by a fault script."""

    start: datetime
    end: datetime


FaultFn = Callable[[FaultType, str, int], FaultWindow]


def _default_fault_fn(fault_type: FaultType, target: str, duration: int) -> FaultWindow:
    """Invoke the unified fault-injection CLI and parse its JSON window."""
    cmd = [
        sys.executable,
        "-m",
        "app.faults.inject",
        "--fault",
        fault_type.value,
        "--target",
        target,
        "--duration",
        str(duration),
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True, check=True)
    payload = json.loads(proc.stdout.strip().splitlines()[-1])
    return FaultWindow(
        start=datetime.fromisoformat(payload["start"]),
        end=datetime.fromisoformat(payload["end"]),
    )


def append_run_log(
    log_path: Path,
    run_id: str,
    fault_type: FaultType,
    target_service: str,
    window_start: datetime,
    window_end: datetime,
    status: str,
    reason: str = "",
) -> None:
    """Append one experiment outcome row to ``runs/run_log.csv``."""
    log_path.parent.mkdir(parents=True, exist_ok=True)
    write_header = not log_path.exists()
    with log_path.open("a", newline="", encoding="utf-8") as fh:
        writer = csv.writer(fh)
        if write_header:
            writer.writerow(RUN_LOG_HEADERS)
        writer.writerow(
            [
                run_id,
                fault_type.value,
                target_service,
                window_start.astimezone(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
                window_end.astimezone(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
                status,
                reason,
            ]
        )


class ExperimentRunner:
    """Orchestrates health check, baseline, fault injection, export, and logging."""

    def __init__(
        self,
        settings: Settings | None = None,
        runs_dir: Path | None = None,
        fault_fn: FaultFn | None = None,
        sleep_fn: Callable[[float], None] = time.sleep,
        transport: httpx.BaseTransport | None = None,
    ) -> None:
        self.settings = settings or get_settings()
        self.runs_dir = runs_dir or (REPO_ROOT / "runs")
        self.fault_fn = fault_fn or _default_fault_fn
        self.sleep_fn = sleep_fn
        self.transport = transport

    def run_one(
        self,
        run_id: str,
        fault_type: FaultType,
        target_service: str,
        duration_sec: int = 300,
        normal_window_sec: int = 300,
    ) -> dict[str, object]:
        """Execute one complete experiment and record its outcome in ``run_log.csv``."""
        folder = RunFolder(self.runs_dir, run_id)
        folder.create()

        window_start = datetime.now(UTC)
        if normal_window_sec > 0:
            logger.info("Recording normal baseline window (%ss) for %s", normal_window_sec, run_id)
            self.sleep_fn(normal_window_sec)

        try:
            fault_win = self.fault_fn(fault_type, target_service, duration_sec)
            window_end = fault_win.end

            change_logger = ChangeLogger(folder.root)
            if fault_type in (FaultType.BAD_DEPLOYMENT, FaultType.CONFIG_ERROR):
                change_logger.log(
                    ChangeEvent(
                        timestamp=fault_win.start,
                        service=target_service,
                        change_type=(
                            "deployment"
                            if fault_type == FaultType.BAD_DEPLOYMENT
                            else "config_change"
                        ),
                        old_version="v1.0.0",
                        new_version="v1.0.1",
                    )
                )
            elif not folder.changes_path.exists():
                folder.changes_path.write_text(
                    "timestamp,service,change_type,old_version,new_version\n",
                    encoding="utf-8",
                )

            folder.label_path.write_text(
                json.dumps(
                    {
                        "run_id": run_id,
                        "root_cause_service": target_service,
                        "fault_type": fault_type.value,
                        "is_decoy_present": False,
                    },
                    indent=2,
                ),
                encoding="utf-8",
            )

            with httpx.Client(timeout=EXPORT_TIMEOUT_SECONDS, transport=self.transport) as client:
                exporters = build_exporters(self.settings, client)
                counts = run_exporters(exporters, window_start, window_end, folder.root)

            meta = RunMeta(
                run_id=run_id,
                fault_type=fault_type,
                target_service=target_service,
                window_start=window_start,
                window_end=window_end,
            )
            folder.meta_path.write_text(meta.model_dump_json(indent=2), encoding="utf-8")
            append_run_log(
                self.runs_dir / "run_log.csv",
                run_id,
                fault_type,
                target_service,
                window_start,
                window_end,
                "ok",
            )
            return {"run_id": run_id, "status": "ok", "counts": counts}
        except Exception as exc:
            window_end = datetime.now(UTC)
            logger.exception("Experiment %s failed: %s", run_id, exc)
            append_run_log(
                self.runs_dir / "run_log.csv",
                run_id,
                fault_type,
                target_service,
                window_start,
                window_end,
                "failed",
                str(exc),
            )
            return {"run_id": run_id, "status": "failed", "reason": str(exc)}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run one controlled RCA fault experiment.")
    parser.add_argument("--run-id", required=True, help="Run ID matching R0001")
    parser.add_argument(
        "--fault",
        required=True,
        type=FaultType,
        choices=list(FaultType),
        help="Fault category",
    )
    parser.add_argument("--target", required=True, help="Target candidate service name")
    parser.add_argument("--duration", type=int, default=300, help="Fault duration in seconds")
    parser.add_argument(
        "--normal-window", type=int, default=300, help="Normal baseline window in seconds"
    )
    args = parser.parse_args(argv)

    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    runner = ExperimentRunner()
    result = runner.run_one(
        run_id=args.run_id,
        fault_type=args.fault,
        target_service=args.target,
        duration_sec=args.duration,
        normal_window_sec=args.normal_window,
    )
    print(json.dumps(result))
    return 0 if result["status"] == "ok" else 1


if __name__ == "__main__":
    sys.exit(main())
