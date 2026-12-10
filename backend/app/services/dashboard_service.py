"""Aggregates numbers for the dashboard page."""

from app.repositories.experiment_repository import ExperimentRepository
from app.repositories.ranking_repository import RankingRepository
from app.repositories.service_repository import ServiceRepository
from app.schemas.dashboard import DashboardSummary
from app.schemas.experiment import ExperimentOut

RECENT_EXPERIMENTS = 5


class DashboardService:
    """Read-only summary of the whole platform."""

    def __init__(
        self,
        services: ServiceRepository,
        experiments: ExperimentRepository,
        rankings: RankingRepository,
    ) -> None:
        self._services = services
        self._experiments = experiments
        self._rankings = rankings

    def summary(self) -> DashboardSummary:
        by_status = self._experiments.count_by_status()
        return DashboardSummary(
            services_total=self._services.count(),
            experiments_total=sum(by_status.values()),
            experiments_by_status=by_status,
            runs_with_ranking=self._rankings.count_runs_with_ranking(),
            recent_experiments=[
                ExperimentOut.model_validate(e)
                for e in self._experiments.recent(RECENT_EXPERIMENTS)
            ],
        )
