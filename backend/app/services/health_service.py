"""Liveness and readiness checks.

* Liveness is a plain (sync) calculation.
* Readiness mixes both worlds: the database check is blocking, so it runs in
  a worker thread; the HTTP probes are async and run concurrently.
"""

import asyncio
import time
from datetime import UTC, datetime

import httpx
from starlette.concurrency import run_in_threadpool

from app.core.config import Settings
from app.db.session import DatabaseManager
from app.schemas.health import DependencyCheck, LivenessResponse, ReadinessResponse


class HttpDependencyProbe:
    """Checks that an HTTP endpoint answers (any status below 500)."""

    def __init__(self, client: httpx.AsyncClient) -> None:
        self._client = client

    async def probe(self, name: str, url: str, *, required: bool = False) -> DependencyCheck:
        started = time.perf_counter()
        try:
            response = await self._client.get(url)
        except httpx.HTTPError as exc:
            return DependencyCheck(
                name=name, required=required, status="down", detail=type(exc).__name__
            )
        latency = round((time.perf_counter() - started) * 1000, 1)
        is_up = response.status_code < 500
        return DependencyCheck(
            name=name,
            required=required,
            status="up" if is_up else "down",
            latency_ms=latency,
            detail=None if is_up else f"HTTP {response.status_code}",
        )


class HealthService:
    """Builds the responses of the health endpoints."""

    def __init__(
        self,
        settings: Settings,
        db: DatabaseManager,
        probe: HttpDependencyProbe,
        started_at: datetime,
    ) -> None:
        self._settings = settings
        self._db = db
        self._probe = probe
        self._started_at = started_at

    def liveness(self) -> LivenessResponse:
        """The process is running (never touches dependencies)."""
        now = datetime.now(UTC)
        return LivenessResponse(
            app=self._settings.app_name,
            version=self._settings.app_version,
            environment=self._settings.environment,
            uptime_seconds=round((now - self._started_at).total_seconds(), 1),
            timestamp=now,
        )

    async def _check_database(self) -> DependencyCheck:
        started = time.perf_counter()
        is_up = await run_in_threadpool(self._db.check)
        return DependencyCheck(
            name="database",
            required=True,
            status="up" if is_up else "down",
            latency_ms=round((time.perf_counter() - started) * 1000, 1),
        )

    async def readiness(self) -> ReadinessResponse:
        """Check the database and the target-system dependencies concurrently."""
        checks = await asyncio.gather(
            self._check_database(),
            self._probe.probe("prometheus", f"{self._settings.prometheus_url}/-/ready"),
            self._probe.probe("jaeger", self._settings.jaeger_url),
        )
        if any(check.required and check.status == "down" for check in checks):
            status = "unavailable"
        elif any(check.status == "down" for check in checks):
            status = "degraded"
        else:
            status = "ready"
        return ReadinessResponse(status=status, checks=list(checks), timestamp=datetime.now(UTC))
