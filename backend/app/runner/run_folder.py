"""The ``runs/R0001/`` folder layout from docs/contracts.md."""

import re
from datetime import datetime
from pathlib import Path

from pydantic import BaseModel, Field

from app.domain.constants import RUN_ID_PATTERN
from app.domain.enums import FaultType

_RUN_ID_RE = re.compile(RUN_ID_PATTERN)


class RunMeta(BaseModel):
    """Content of ``meta.json`` (written by the runner)."""

    run_id: str = Field(pattern=RUN_ID_PATTERN)
    fault_type: FaultType
    target_service: str
    window_start: datetime
    window_end: datetime


class RunFolder:
    """Paths and helpers for one run folder. Safe against path tricks in ``run_id``."""

    META = "meta.json"
    CHANGES = "changes.csv"
    LABEL = "label.json"
    METRICS = "metrics.csv"
    TRACES = "traces.json"
    LOGS = "logs"

    def __init__(self, runs_dir: Path, run_id: str) -> None:
        if not _RUN_ID_RE.fullmatch(run_id):
            raise ValueError(f"Invalid run id: {run_id!r}")
        self.run_id = run_id
        self.root = Path(runs_dir) / run_id

    @property
    def meta_path(self) -> Path:
        return self.root / self.META

    @property
    def changes_path(self) -> Path:
        return self.root / self.CHANGES

    @property
    def label_path(self) -> Path:
        return self.root / self.LABEL

    @property
    def metrics_path(self) -> Path:
        return self.root / self.METRICS

    @property
    def traces_path(self) -> Path:
        return self.root / self.TRACES

    @property
    def logs_dir(self) -> Path:
        return self.root / self.LOGS

    def create(self) -> Path:
        """Create the folder and its ``logs/`` sub-folder; fail if it already exists."""
        self.root.mkdir(parents=True, exist_ok=False)
        self.logs_dir.mkdir()
        return self.root

    def write_meta(self, meta: RunMeta) -> Path:
        """Write ``meta.json`` (UTC timestamps, indented for easy reading)."""
        if meta.run_id != self.run_id:
            raise ValueError("meta.run_id does not match the folder's run id")
        self.meta_path.write_text(meta.model_dump_json(indent=2), encoding="utf-8")
        return self.meta_path

    def missing_files(self) -> list[str]:
        """Names of required files that are absent or empty (empty = run failed)."""
        required = [
            self.meta_path,
            self.changes_path,
            self.label_path,
            self.metrics_path,
            self.traces_path,
        ]
        missing = [p.name for p in required if not p.is_file() or p.stat().st_size == 0]
        if not self.logs_dir.is_dir() or not any(self.logs_dir.iterdir()):
            missing.append(f"{self.LOGS}/")
        return missing

    def is_complete(self) -> bool:
        return not self.missing_files()
