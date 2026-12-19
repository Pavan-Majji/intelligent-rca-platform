"""Unit tests for the Week 4 change-event logger and decoy changes."""

import csv
import json
import random
from datetime import UTC, datetime
from pathlib import Path

from app.faults.changes import (
    CHANGES_COLUMNS,
    ChangeEvent,
    ChangeLogger,
    inject_decoy_change,
    should_inject_decoy,
    write_label_json,
)

SERVICES = ["frontend", "cart", "checkout", "payment", "product-catalog"]


def test_change_logger_writes_valid_csv_without_leakage(tmp_path: Path) -> None:
    """changes.csv has exact contract columns and never includes decoy/is_cause."""
    logger = ChangeLogger(tmp_path)
    ts = datetime(2026, 12, 31, 10, 15, 0, tzinfo=UTC)
    logger.log(ChangeEvent(ts, "cart", "version_bump", "1.0.0", "1.0.1"))

    with (tmp_path / "changes.csv").open(encoding="utf-8") as handle:
        rows = list(csv.reader(handle))

    assert tuple(rows[0]) == CHANGES_COLUMNS
    assert "decoy" not in rows[0]
    assert "is_cause" not in rows[0]
    assert rows[1] == ["2026-12-31T10:15:00Z", "cart", "version_bump", "1.0.0", "1.0.1"]


def test_pilot_20_runs_decoy_rate_and_label_separation(tmp_path: Path) -> None:
    """Simulate 20 pilot runs: ~1/3 get decoys, recorded only in label.json."""
    rng = random.Random(42)
    decoy_count = 0
    now = datetime(2026, 12, 31, 10, 0, 0, tzinfo=UTC)

    for idx in range(1, 21):
        run_dir = tmp_path / f"R{idx:04d}"
        target = "cart"
        decoy_svc: str | None = None

        if should_inject_decoy(rng=rng):
            decoy_svc = inject_decoy_change(
                run_dir,
                services=SERVICES,
                target=target,
                timestamp=now,
                rng=rng,
                apply_docker=False,
            )
            assert decoy_svc != target
            decoy_count += 1

        label_path = write_label_json(
            run_dir,
            run_id=f"R{idx:04d}",
            root_cause=target,
            fault_type="network_delay",
            start=now,
            end=now,
            decoy_service=decoy_svc,
        )
        label = json.loads(label_path.read_text(encoding="utf-8"))
        assert label["decoy_service"] == decoy_svc

    assert 4 <= decoy_count <= 10
