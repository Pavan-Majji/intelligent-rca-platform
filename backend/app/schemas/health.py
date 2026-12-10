"""Health-check schemas."""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel


class LivenessResponse(BaseModel):
    """The process is up."""

    status: Literal["ok"] = "ok"
    app: str
    version: str
    environment: str
    uptime_seconds: float
    timestamp: datetime


class DependencyCheck(BaseModel):
    """Result of checking one dependency."""

    name: str
    required: bool
    status: Literal["up", "down"]
    latency_ms: float | None = None
    detail: str | None = None


class ReadinessResponse(BaseModel):
    """The service can do its work.

    * ``ready``       - every dependency is up
    * ``degraded``    - only optional dependencies (Prometheus, Jaeger) are down
    * ``unavailable`` - a required dependency (the database) is down
    """

    status: Literal["ready", "degraded", "unavailable"]
    checks: list[DependencyCheck]
    timestamp: datetime
