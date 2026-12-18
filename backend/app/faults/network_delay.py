"""Network delay fault injector using ``tc netem`` inside the target container."""

from app.domain.enums import FaultType
from app.faults._docker import CommandRunner, run_docker
from app.faults.base import FaultInjector
from app.faults.registry import default_registry


@default_registry.register
class NetworkDelayInjector(FaultInjector):
    """Inject packet delay on ``eth0`` inside the target container."""

    fault_type = FaultType.NETWORK_DELAY

    def __init__(self, delay_ms: int = 200, runner: CommandRunner | None = None) -> None:
        self._delay_ms = delay_ms
        self._runner = runner

    def _docker(self, *args: str) -> None:
        if self._runner is not None:
            run_docker(args, runner=self._runner)
        else:
            run_docker(args)

    def inject(self, target: str) -> None:
        """Add a ``tc netem`` delay rule on ``eth0``."""
        self._docker(
            "exec",
            target,
            "tc",
            "qdisc",
            "add",
            "dev",
            "eth0",
            "root",
            "netem",
            "delay",
            f"{self._delay_ms}ms",
        )

    def undo(self, target: str) -> None:
        """Remove the ``tc netem`` rule from ``eth0``."""
        self._docker("exec", target, "tc", "qdisc", "del", "dev", "eth0", "root")
