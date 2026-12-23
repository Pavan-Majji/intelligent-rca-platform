"""Unit tests for the Week 4/5 change-event logger and decoy changes."""

import csv
import json
import random
from datetime import UTC, datetime
from pathlib import Path

from app.faults.changes import (
    CHANGES_COLUMNS,
    REAL_CHANGE_TYPES,
    ChangeEvent,
    ChangeLogger,
    inject_decoy_change,
    sample_change_timestamp,
    should_inject_decoy,
    summarize_change_offsets,
    write_label_json,
)

SERVICES = ["frontend", "cart", "checkout", "payment", "product-catalog"]


def test_change_logger_writes_valid_csv_without_leakage(tmp_path: Path) -> None:
    """changes.csv has exact contract columns and never includes decoy/is_cause."""
    logger = ChangeLogger(tmp_path)
    ts = datetime(2026, 12, 31, 10, 15, 0, tzinfo=UTC)
    logger.log(ChangeEvent(ts, "cart", "deployment", "1.0.0", "1.0.1"))

    with (tmp_path / "changes.csv").open(encoding="utf-8") as handle:
        rows = list(csv.reader(handle))

    assert tuple(rows[0]) == CHANGES_COLUMNS
    assert "decoy" not in rows[0]
    assert "is_cause" not in rows[0]
    assert rows[1] == ["2026-12-31T10:15:00Z", "cart", "deployment", "1.0.0", "1.0.1"]


def test_pilot_20_runs_decoy_rate_types_and_offsets(tmp_path: Path) -> None:
    """Decoys use REAL_CHANGE_TYPES, similar offsets, and stay only in label.json."""
    rng = random.Random(42)
    decoy_count = 0
    now = datetime(2026, 12, 31, 10, 0, 0, tzinfo=UTC)
    run_dirs: list[Path] = []

    for idx in range(1, 21):
        run_dir = tmp_path / f"R{idx:04d}"
        run_dirs.append(run_dir)
        target = "cart"
        decoy_svc: str | None = None

        # Log a real fault-linked change for comparison
        real_ts = sample_change_timestamp(now, rng=rng)
        ChangeLogger(run_dir).log(
            ChangeEvent(real_ts, target, rng.choice(REAL_CHANGE_TYPES), "1.0.0", "1.0.1")
        )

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

    offsets = summarize_change_offsets(run_dirs)
    assert 4 <= decoy_count <= 10
    assert all(0.1 <= m <= 2.0 for m in offsets["real"])
    assert all(0.1 <= m <= 2.0 for m in offsets["decoy"])
