"""Unit tests for fault, telemetry and runner building blocks."""

import json
from datetime import UTC, datetime
from pathlib import Path

import pytest

from app.domain.enums import FaultType
from app.faults.base import FaultInjector
from app.faults.inject import main
from app.faults.registry import FaultRegistry
from app.runner.run_folder import RunFolder, RunMeta
from app.telemetry.base import ExportError, TelemetryExporter, run_exporters


class RecordingFault(FaultInjector):
    fault_type = FaultType.NETWORK_DELAY

    def __init__(self) -> None:
        self.calls: list[str] = []

    def inject(self, target: str) -> None:
        self.calls.append(f"inject:{target}")

    def undo(self, target: str) -> None:
        self.calls.append(f"undo:{target}")


def test_fault_run_always_undoes_even_when_sleep_fails():
    fault = RecordingFault()

    def boom(_: float) -> None:
        raise KeyboardInterrupt

    with pytest.raises(KeyboardInterrupt):
        fault.run("cart", 60, sleep=boom)
    assert fault.calls == ["inject:cart", "undo:cart"]


def test_registry_rejects_duplicates_and_returns_none_when_missing():
    registry = FaultRegistry()
    assert registry.get(FaultType.NETWORK_DELAY) is None
    registry.register(RecordingFault)
    assert isinstance(registry.get(FaultType.NETWORK_DELAY), RecordingFault)
    with pytest.raises(ValueError):
        registry.register(RecordingFault)


def test_cli_not_implemented_exit_code(capsys):
    code = main(
        ["--fault", "service_crash", "--target", "cart", "--duration", "60"], FaultRegistry()
    )
    assert code == 2
    assert json.loads(capsys.readouterr().err)["ok"] is False


def test_cli_success_prints_contract_json(capsys):
    registry = FaultRegistry()
    registry.register(RecordingFault)
    code = main(
        ["--fault", "network_delay", "--target", "cart", "--duration", "60"],
        registry,
        sleep=lambda _: None,
    )
    out = json.loads(capsys.readouterr().out)
    assert code == 0
    assert out["ok"] is True and out["target"] == "cart"
    assert out["start"].endswith("Z") and out["end"].endswith("Z")


def test_cli_rejects_bad_duration(capsys):
    assert (
        main(["--fault", "network_delay", "--target", "cart", "--duration", "5"], FaultRegistry())
        == 1
    )


class FakeExporter(TelemetryExporter):
    def __init__(self, name: str, count: int) -> None:
        self.name = name
        self._count = count

    def export(self, start, end, out_dir) -> int:
        return self._count


def test_run_exporters_returns_counts_and_fails_on_zero(tmp_path: Path):
    now = datetime.now(UTC)
    assert run_exporters([FakeExporter("metrics", 10)], now, now, tmp_path) == {"metrics": 10}
    with pytest.raises(ExportError):
        run_exporters([FakeExporter("traces", 0)], now, now, tmp_path)


def test_run_folder_layout_and_completeness(tmp_path: Path):
    folder = RunFolder(tmp_path, "R0001")
    folder.create()
    assert folder.logs_dir.is_dir()
    meta = RunMeta(
        run_id="R0001",
        fault_type=FaultType.API_TIMEOUT,
        target_service="cart",
        window_start=datetime(2026, 12, 23, 10, 0, tzinfo=UTC),
        window_end=datetime(2026, 12, 23, 10, 5, tzinfo=UTC),
    )
    folder.write_meta(meta)
    assert json.loads(folder.meta_path.read_text())["fault_type"] == "api_timeout"
    assert not folder.is_complete()
    assert "metrics.csv" in folder.missing_files()

    for path in (folder.changes_path, folder.label_path, folder.metrics_path, folder.traces_path):
        path.write_text("x")
    (folder.logs_dir / "cart.log").write_text("x")
    assert folder.is_complete()


def test_run_folder_rejects_unsafe_ids_and_duplicates(tmp_path: Path):
    for bad in ("../etc", "R1", "r0001", "R0001/x"):
        with pytest.raises(ValueError):
            RunFolder(tmp_path, bad)
    RunFolder(tmp_path, "R0002").create()
    with pytest.raises(FileExistsError):
        RunFolder(tmp_path, "R0002").create()
