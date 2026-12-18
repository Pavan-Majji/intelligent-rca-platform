"""Bad deployment fault injector: stops and restarts the target container."""

from app.domain.enums import FaultType
from app.faults._docker import CommandRunner, run_docker
from app.faults.base import FaultInjector
from app.faults.registry import default_registry


@default_registry.register
class BadDeploymentInjector(FaultInjector):
    """Simulate a bad deployment by taking the target offline and rolling back."""

    fault_type = FaultType.BAD_DEPLOYMENT

    def __init__(self, runner: CommandRunner | None = None) -> None:
        self._runner = runner

    def _docker(self, *args: str) -> None:
        if self._runner is not None:
            run_docker(args, runner=self._runner)
        else:
            run_docker(args)

    def inject(self, target: str) -> None:
        """Stop the target container to simulate a faulty rollout."""
        self._docker("stop", target)

    def undo(self, target: str) -> None:
        """Start the target container again to simulate rollback."""
        self._docker("start", target)
