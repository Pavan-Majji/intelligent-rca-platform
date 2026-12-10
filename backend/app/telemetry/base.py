"""Contract shared by all exporters (docs/contracts.md)."""

from abc import ABC, abstractmethod
from collections.abc import Iterable
from datetime import datetime
from pathlib import Path
from typing import ClassVar


class ExportError(RuntimeError):
    """An exporter returned no data, which means the run failed."""


class TelemetryExporter(ABC):
    """Writes one kind of telemetry into a run folder."""

    #: Short name used in logs and error messages, for example "metrics".
    name: ClassVar[str]

    @abstractmethod
    def export(self, start: datetime, end: datetime, out_dir: Path) -> int:
        """Save the data for ``[start, end]`` under ``out_dir``.

        Returns the number of rows or files saved. **Zero means the run failed.**
        """


def run_exporters(
    exporters: Iterable[TelemetryExporter], start: datetime, end: datetime, out_dir: Path
) -> dict[str, int]:
    """Run every exporter; raise ``ExportError`` if any of them saved nothing."""
    saved: dict[str, int] = {}
    for exporter in exporters:
        count = exporter.export(start, end, out_dir)
        if count <= 0:
            raise ExportError(f"Exporter '{exporter.name}' saved no data for {start} - {end}.")
        saved[exporter.name] = count
    return saved
