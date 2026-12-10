"""Dashboard schema."""

from pydantic import BaseModel

from app.domain.enums import ExperimentStatus
from app.schemas.experiment import ExperimentOut


class DashboardSummary(BaseModel):
    services_total: int
    experiments_total: int
    experiments_by_status: dict[ExperimentStatus, int]
    runs_with_ranking: int
    recent_experiments: list[ExperimentOut]
