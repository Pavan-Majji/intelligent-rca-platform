"""Network delay fault injector using ``tc netem`` inside the target container."""

from app.domain.enums import FaultType
from app.faults._docker import CommandRunner, run_docker
from app.faults.base import FaultInjector
from app.faults.registry import default_registry


@default_registry.register
class NetworkDelayInjector(FaultInjector):
    """Inject packet-level latency on ``eth0`` without pausing the container."""

    fault_type = FaultType.NETWORK_DELAY

    def __init__(self, delay_ms: int = 200, runner: CommandRunner | None = None) -> None:
        self._delay_ms = delay_ms
        self._runner = runner

    def _docker(self, *args: str) -> None:
        run_docker(args, runner=self._runner)

    def inject(self, target: str) -> None:
        """Add or replace a ``tc netem`` delay rule on ``eth0``."""
        self._docker(
            "exec",
            "--privileged",
            target,
            "tc",
            "qdisc",
            "replace",
            "dev",
            "eth0",
            "root",
            "netem",
            "delay",
            f"{self._delay_ms}ms",
        )

    def undo(self, target: str) -> None:
        """Remove the ``tc netem`` rule from ``eth0``."""
        self._docker("exec", "--privileged", target, "tc", "qdisc", "del", "dev", "eth0", "root")
