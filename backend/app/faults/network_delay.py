"""Network delay fault injector using ``tc netem`` via a NET_ADMIN sidecar."""

from app.domain.enums import FaultType
from app.faults._docker import CommandRunner, run_docker
from app.faults.base import FaultInjector
from app.faults.registry import default_registry

DEFAULT_NETEM_IMAGE = "nicolaka/netshoot"


@default_registry.register
class NetworkDelayInjector(FaultInjector):
    """Inject packet-level latency on ``eth0`` without pausing the container."""

    fault_type = FaultType.NETWORK_DELAY

    def __init__(
        self,
        delay_ms: int = 200,
        netem_image: str = DEFAULT_NETEM_IMAGE,
        runner: CommandRunner | None = None,
    ) -> None:
        self._delay_ms = delay_ms
        self._netem_image = netem_image
        self._runner = runner

    def _docker(self, *args: str) -> None:
        run_docker(args, runner=self._runner)

    def _run_tc(self, target: str, *tc_args: str) -> None:
        self._docker(
            "run",
            "--rm",
            "--cap-add=NET_ADMIN",
            f"--network=container:{target}",
            self._netem_image,
            "tc",
            *tc_args,
        )

    def inject(self, target: str) -> None:
        """Add or replace a ``tc netem`` delay rule on ``eth0``."""
        self._run_tc(
            target,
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
        self._run_tc(target, "qdisc", "del", "dev", "eth0", "root")
