"""Bad deployment fault injector: restarts target with a version marker."""

from app.domain.enums import FaultType
from app.faults._docker import CommandRunner, run_docker
from app.faults.base import FaultInjector
from app.faults.registry import default_registry


@default_registry.register
class BadDeploymentInjector(FaultInjector):
    """Simulate a bad deployment by logging a version rollout and restarting."""

    fault_type = FaultType.BAD_DEPLOYMENT

    def __init__(
        self,
        bad_version: str = "v2.0.0-bad",
        good_version: str = "v1.0.0",
        runner: CommandRunner | None = None,
    ) -> None:
        self._bad_version = bad_version
        self._good_version = good_version
        self._runner = runner

    def _docker(self, *args: str) -> None:
        run_docker(args, runner=self._runner)

    def inject(self, target: str) -> None:
        """Emit a bad-deployment version marker in container logs and restart."""
        self._docker("exec", target, "sh", "-c", f"echo DEPLOY_VERSION={self._bad_version}")
        self._docker("restart", target)

    def undo(self, target: str) -> None:
        """Roll back to the good version marker and restart the container."""
        self._docker("exec", target, "sh", "-c", f"echo DEPLOY_VERSION={self._good_version}")
        self._docker("restart", target)
