"""Unit tests for all six fault injectors and the unified CLI."""

import json
import subprocess
from unittest.mock import MagicMock, patch

import pytest

from app.domain.enums import FaultType
from app.faults import default_registry
from app.faults.inject import main as inject_main


def _ok_runner(calls: list[list[str]]):
    def _run(cmd: list[str], **_kwargs: object) -> subprocess.CompletedProcess[str]:
        calls.append(cmd)
        return subprocess.CompletedProcess(cmd, 0, stdout="", stderr="")

    return _run


def _ok_post(http_calls: list[dict[str, object]]):
    def _post(url: str, **kwargs: object) -> MagicMock:
        http_calls.append({"url": url, **kwargs})
        resp = MagicMock()
        resp.raise_for_status.return_value = None
        return resp

    return _post


def test_all_six_fault_types_registered() -> None:
    """Every FaultType enum member must be registered in default_registry."""
    assert set(default_registry.available()) == set(FaultType)


@pytest.mark.parametrize("fault_type", list(FaultType))
def test_each_injector_injects_and_undoes(fault_type: FaultType) -> None:
    """Each injector runs inject and undo without touching real Docker or network."""
    calls: list[list[str]] = []
    http_calls: list[dict[str, object]] = []
    injector = default_registry.get(fault_type)
    assert injector is not None

    def _ok_get(*_args: object, **_kwargs: object) -> MagicMock:
        resp = MagicMock()
        resp.json.return_value = {"flags": {"paymentUnreachable": {"defaultVariant": "off"}}}
        return resp

    with (
        patch("app.faults._docker.subprocess.run", side_effect=_ok_runner(calls)),
        patch("app.faults.api_timeout.httpx.get", side_effect=_ok_get),
        patch("app.faults.api_timeout.httpx.post", side_effect=_ok_post(http_calls)),
    ):
        window = injector.run("cart", 30, sleep=lambda _s: None)

    assert window.start <= window.end
    if fault_type == FaultType.API_TIMEOUT:
        assert len(http_calls) == 2
        assert (
            http_calls[0]["json"]["data"]["flags"]["paymentUnreachable"]["defaultVariant"] == "on"
        )  # type: ignore[index]
        assert (
            http_calls[1]["json"]["data"]["flags"]["paymentUnreachable"]["defaultVariant"] == "off"
        )  # type: ignore[index]
    elif fault_type == FaultType.BAD_DEPLOYMENT:
        assert len(calls) == 4
        assert "restart" in calls[1]
        assert "restart" in calls[3]
    elif fault_type == FaultType.NETWORK_DELAY:
        assert len(calls) == 2
        assert "tc" in calls[0] and "netem" in calls[0]
        assert "pause" not in calls[0] and "unpause" not in calls[1]
    else:
        assert len(calls) == 2
        assert calls[0][0] == "docker"
        assert calls[1][0] == "docker"


def test_undo_runs_even_when_sleep_raises() -> None:
    """FaultInjector.run() must still call undo() if the wait is interrupted."""
    calls: list[list[str]] = []
    injector = default_registry.get(FaultType.SERVICE_CRASH)
    assert injector is not None

    def _boom(_seconds: float) -> None:
        raise KeyboardInterrupt("interrupted")

    with (
        patch("app.faults._docker.subprocess.run", side_effect=_ok_runner(calls)),
        pytest.raises(KeyboardInterrupt),
    ):
        injector.run("cart", 30, sleep=_boom)

    assert calls == [["docker", "stop", "cart"], ["docker", "start", "cart"]]


def test_cli_outputs_utc_json_and_zero_exit(capsys: pytest.CaptureFixture[str]) -> None:
    """CLI prints {ok, fault, target, start, end} with UTC Z timestamps and exits 0."""
    calls: list[list[str]] = []
    with patch("app.faults._docker.subprocess.run", side_effect=_ok_runner(calls)):
        code = inject_main(
            ["--fault", "network_delay", "--target", "cart", "--duration", "60"],
            sleep=lambda _s: None,
        )

    assert code == 0
    payload = json.loads(capsys.readouterr().out.strip())
    assert payload["ok"] is True
    assert payload["fault"] == "network_delay"
    assert payload["target"] == "cart"
    assert payload["start"].endswith("Z")
    assert payload["end"].endswith("Z")


def test_cli_rejects_out_of_range_duration() -> None:
    """Duration outside 30-3600 seconds returns exit code 1."""
    assert inject_main(["--fault", "service_crash", "--target", "cart", "--duration", "5"]) == 1
