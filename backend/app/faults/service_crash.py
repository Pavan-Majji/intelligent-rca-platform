"""Service crash fault injector: stops and restarts the target container."""

from app.domain.enums import FaultType
from app.faults._docker import CommandRunner, run_docker
from app.faults.base import FaultInjector
from app.faults.registry import default_registry


@default_registry.register
class ServiceCrashInjector(FaultInjector):
    """Simulate a service crash by stopping and restarting its container."""

    fault_type = FaultType.SERVICE_CRASH

    def __init__(self, runner: CommandRunner | None = None) -> None:
        self._runner = runner

    def _docker(self, *args: str) -> None:
        if self._runner is not None:
            run_docker(args, runner=self._runner)
        else:
            run_docker(args)

    def inject(self, target: str) -> None:
        """Stop the target service container."""
        self._docker("stop", target)

    def undo(self, target: str) -> None:
        """Start the target service container again."""
        self._docker("start", target)
