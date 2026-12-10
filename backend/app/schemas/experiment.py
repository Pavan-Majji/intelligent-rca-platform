"""Experiment schemas."""

from datetime import datetime

from pydantic import BaseModel, Field

from app.domain.constants import (
    DEFAULT_FAULT_DURATION_SECONDS,
    MAX_FAULT_DURATION_SECONDS,
    MIN_FAULT_DURATION_SECONDS,
)
from app.domain.enums import ExperimentStatus, FaultType
from app.schemas.common import ORMSchema


class ExperimentCreate(BaseModel):
    """Request body of ``POST /experiments/run``."""

    fault_type: FaultType
    target_service: str = Field(min_length=1, max_length=64, pattern=r"^[a-z0-9][a-z0-9-]*$")
    duration_seconds: int = Field(
        default=DEFAULT_FAULT_DURATION_SECONDS,
        ge=MIN_FAULT_DURATION_SECONDS,
        le=MAX_FAULT_DURATION_SECONDS,
        description="How long the fault stays active",
    )


class ExperimentOut(ORMSchema):
    run_id: str
    fault_type: FaultType
    target_service: str
    duration_seconds: int
    status: ExperimentStatus
    created_at: datetime
    started_at: datetime | None = None
    finished_at: datetime | None = None
