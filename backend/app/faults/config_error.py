"""Configuration error fault injector: pauses/unpauses target to simulate misconfig outage."""

from app.domain.enums import FaultType
from app.faults._docker import CommandRunner, run_docker
from app.faults.base import FaultInjector
from app.faults.registry import default_registry


@default_registry.register
class ConfigErrorInjector(FaultInjector):
    """Simulate a configuration error by pausing and unpausing the target container."""

    fault_type = FaultType.CONFIG_ERROR

    def __init__(self, runner: CommandRunner | None = None) -> None:
        self._runner = runner

    def _docker(self, *args: str) -> None:
        if self._runner is not None:
            run_docker(args, runner=self._runner)
        else:
            run_docker(args)

    def inject(self, target: str) -> None:
        """Pause the target container to simulate a broken configuration."""
        self._docker("pause", target)

    def undo(self, target: str) -> None:
        """Unpause the target container to restore normal operation."""
        self._docker("unpause", target)
