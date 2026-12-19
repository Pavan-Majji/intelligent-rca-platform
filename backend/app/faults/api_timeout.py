"""API timeout fault injector: adds severe latency on ``eth0`` to trigger timeouts."""

from app.domain.enums import FaultType
from app.faults._docker import CommandRunner, run_docker
from app.faults.base import FaultInjector
from app.faults.registry import default_registry


@default_registry.register
class ApiTimeoutInjector(FaultInjector):
    """Simulate API timeouts by injecting high network delay on the target."""

    fault_type = FaultType.API_TIMEOUT

    def __init__(self, timeout_delay_ms: int = 5000, runner: CommandRunner | None = None) -> None:
        self._timeout_delay_ms = timeout_delay_ms
        self._runner = runner

    def _docker(self, *args: str) -> None:
        if self._runner is not None:
            run_docker(args, runner=self._runner)
        else:
            run_docker(args)

    def inject(self, target: str) -> None:
        """Pause the target container to force API request timeouts."""
        self._docker("pause", target)

    def undo(self, target: str) -> None:
        """Unpause the target container to restore API responses."""
        self._docker("unpause", target)
