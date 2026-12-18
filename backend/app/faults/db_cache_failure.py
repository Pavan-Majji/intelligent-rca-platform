"""Database/cache failure injector: stops and restarts a dependency container."""

from app.domain.enums import FaultType
from app.faults._docker import CommandRunner, run_docker
from app.faults.base import FaultInjector
from app.faults.registry import default_registry


@default_registry.register
class DbCacheFailureInjector(FaultInjector):
    """Simulate a database or cache outage by stopping its container."""

    fault_type = FaultType.DB_CACHE_FAILURE

    def __init__(self, runner: CommandRunner | None = None) -> None:
        self._runner = runner

    def _docker(self, *args: str) -> None:
        if self._runner is not None:
            run_docker(args, runner=self._runner)
        else:
            run_docker(args)

    def inject(self, target: str) -> None:
        """Stop the target database or cache container."""
        self._docker("stop", target)

    def undo(self, target: str) -> None:
        """Start the target database or cache container again."""
        self._docker("start", target)
