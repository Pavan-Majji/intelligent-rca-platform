"""Software change-event logger (``changes.csv``) and decoy-change helper (Teja)."""

import csv
import json
import random
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

from app.faults._docker import CommandRunner, run_docker
from app.faults.base import utc_iso

CHANGES_COLUMNS = ("timestamp", "service", "change_type", "old_version", "new_version")


@dataclass(frozen=True)
class ChangeEvent:
    """One row in ``changes.csv``. Never includes decoy or label fields."""

    timestamp: datetime
    service: str
    change_type: str
    old_version: str
    new_version: str

    def to_row(self) -> list[str]:
        return [
            utc_iso(self.timestamp),
            self.service,
            self.change_type,
            self.old_version,
            self.new_version,
        ]


class ChangeLogger:
    """Appends software-change events to ``<run_dir>/changes.csv``."""

    def __init__(self, run_dir: Path) -> None:
        self.csv_path = run_dir / "changes.csv"

    def log(self, event: ChangeEvent) -> Path:
        """Write ``event`` to ``changes.csv``, creating the header if needed."""
        self.csv_path.parent.mkdir(parents=True, exist_ok=True)
        write_header = not self.csv_path.exists() or self.csv_path.stat().st_size == 0
        with self.csv_path.open("a", newline="", encoding="utf-8") as handle:
            writer = csv.writer(handle)
            if write_header:
                writer.writerow(CHANGES_COLUMNS)
            writer.writerow(event.to_row())
        return self.csv_path


def should_inject_decoy(
    rng: random.Random | None = None,
    probability: float = 1 / 3,
) -> bool:
    """Return True for roughly one third of runs."""
    generator = rng or random.Random()
    return generator.random() < probability


def pick_decoy_service(
    services: Sequence[str],
    target: str,
    rng: random.Random | None = None,
) -> str:
    """Pick a non-root-cause service for a harmless decoy change."""
    candidates = [svc for svc in services if svc != target]
    if not candidates:
        raise ValueError("Need at least one service other than the root-cause target.")
    generator = rng or random.Random()
    return generator.choice(candidates)


def inject_decoy_change(
    run_dir: Path,
    *,
    services: Sequence[str],
    target: str,
    timestamp: datetime | None = None,
    rng: random.Random | None = None,
    apply_docker: bool = False,
    runner: CommandRunner | None = None,
) -> str:
    """Log a harmless restart/version_bump on a non-target service and return its name."""
    generator = rng or random.Random()
    decoy_service = pick_decoy_service(services, target, rng=generator)
    change_type = generator.choice(["restart", "version_bump"])
    old_ver = "1.0.0"
    new_ver = "1.0.0" if change_type == "restart" else "1.0.1"

    if apply_docker:
        run_docker(["restart", decoy_service], runner=runner)

    logger = ChangeLogger(run_dir)
    logger.log(
        ChangeEvent(
            timestamp=timestamp or datetime.now(UTC),
            service=decoy_service,
            change_type=change_type,
            old_version=old_ver,
            new_version=new_ver,
        )
    )
    return decoy_service


def write_label_json(
    run_dir: Path,
    *,
    run_id: str,
    root_cause: str,
    fault_type: str,
    start: datetime,
    end: datetime,
    decoy_service: str | None = None,
) -> Path:
    """Write ``label.json`` with ground truth and optional decoy marker."""
    run_dir.mkdir(parents=True, exist_ok=True)
    label_path = run_dir / "label.json"
    payload = {
        "run_id": run_id,
        "root_cause": root_cause,
        "fault_type": fault_type,
        "start": utc_iso(start),
        "end": utc_iso(end),
        "decoy_service": decoy_service,
    }
    label_path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    return label_path
