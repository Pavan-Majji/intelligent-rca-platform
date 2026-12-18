"""Shared Docker CLI runner for fault injectors."""

import subprocess
from collections.abc import Callable, Sequence

CommandRunner = Callable[..., subprocess.CompletedProcess[str]]


def run_docker(
    args: Sequence[str],
    *,
    runner: CommandRunner | None = None,
) -> subprocess.CompletedProcess[str]:
    """Execute a ``docker`` subcommand and raise ``RuntimeError`` on failure."""
    exec_fn = runner or subprocess.run
    cmd = ["docker", *args]
    try:
        return exec_fn(cmd, check=True, capture_output=True, text=True)
    except subprocess.CalledProcessError as exc:
        detail = (exc.stderr or exc.stdout or str(exc)).strip()
        raise RuntimeError(f"docker {' '.join(args)} failed: {detail}") from exc
