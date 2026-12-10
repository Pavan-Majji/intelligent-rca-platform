"""Base class that every fault type implements."""

import time
from abc import ABC, abstractmethod
from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import ClassVar

from app.domain.enums import FaultType


def utc_iso(moment: datetime) -> str:
    """Format a datetime as ``2026-12-23T10:15:00Z`` (the project timestamp format)."""
    return moment.astimezone(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


@dataclass(frozen=True)
class FaultWindow:
    """When the fault was really active."""

    start: datetime
    end: datetime

    def to_dict(self) -> dict[str, str]:
        return {"start": utc_iso(self.start), "end": utc_iso(self.end)}


class FaultInjector(ABC):
    """One fault type. Subclasses implement ``inject`` and ``undo`` only."""

    fault_type: ClassVar[FaultType]

    @abstractmethod
    def inject(self, target: str) -> None:
        """Start the fault on ``target`` (a service name)."""

    @abstractmethod
    def undo(self, target: str) -> None:
        """Remove the fault and restore normal behaviour."""

    def run(
        self,
        target: str,
        duration_seconds: int,
        *,
        sleep: Callable[[float], None] = time.sleep,
    ) -> FaultWindow:
        """Inject, hold for the duration, always undo, and report the real window."""
        start = datetime.now(UTC)
        self.inject(target)
        try:
            sleep(duration_seconds)
        finally:
            self.undo(target)
        return FaultWindow(start=start, end=datetime.now(UTC))
