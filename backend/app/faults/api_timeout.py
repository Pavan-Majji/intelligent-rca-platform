"""API timeout fault injector using flagd failure flags (non-pausing)."""

from collections.abc import Callable
from typing import Any

import httpx

from app.domain.enums import FaultType
from app.faults.base import FaultInjector
from app.faults.registry import default_registry

SERVICE_TIMEOUT_FLAGS: dict[str, str] = {
    "payment": "paymentUnreachable",
    "image-provider": "imageSlowLoad",
    "shipping": "intlShippingSlowdown",
}


@default_registry.register
class ApiTimeoutInjector(FaultInjector):
    """Simulate API timeouts by enabling a flagd failure flag without pausing."""

    fault_type = FaultType.API_TIMEOUT

    def __init__(
        self,
        flagd_url: str = "http://localhost:8080/feature",
        http_get: Callable[..., Any] | None = None,
        http_post: Callable[..., Any] | None = None,
    ) -> None:
        self._flagd_url = flagd_url.rstrip("/")
        self._http_get = http_get
        self._http_post = http_post

    def _set_flag(self, target: str, variant: str) -> None:
        flag_name = SERVICE_TIMEOUT_FLAGS.get(target, "paymentUnreachable")
        get_fn = self._http_get or httpx.get
        post_fn = self._http_post or httpx.post

        read_resp = get_fn(f"{self._flagd_url}/api/read-file", timeout=5.0)
        read_resp.raise_for_status()
        data = read_resp.json()
        data.setdefault("flags", {}).setdefault(flag_name, {})["defaultVariant"] = variant

        write_resp = post_fn(
            f"{self._flagd_url}/api/write-to-file",
            json={"data": data},
            timeout=5.0,
        )
        write_resp.raise_for_status()

    def inject(self, target: str) -> None:
        """Enable the timeout/unreachable flagd flag for ``target``."""
        self._set_flag(target, "on")

    def undo(self, target: str) -> None:
        """Disable the timeout/unreachable flagd flag for ``target``."""
        self._set_flag(target, "off")
