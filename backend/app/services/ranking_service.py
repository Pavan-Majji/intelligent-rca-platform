"""Business logic for root-cause rankings."""

import logging
from datetime import UTC, datetime

from app.core.exceptions import DomainValidationError, NotFoundError
from app.repositories.ranking_repository import RankingRepository
from app.schemas.ranking import RankingEntryOut, RankingIngest, RankingOut
from app.services.catalog_service import ServiceCatalogService
from app.services.experiment_service import ExperimentService

logger = logging.getLogger(__name__)


class RankingService:
    """Stores model rankings and returns them to the dashboard."""

    def __init__(
        self,
        repo: RankingRepository,
        experiments: ExperimentService,
        catalog: ServiceCatalogService,
    ) -> None:
        self._repo = repo
        self._experiments = experiments
        self._catalog = catalog

    def store(self, run_id: str, payload: RankingIngest) -> RankingOut:
        """Validate and save a ranking; ranks are computed here (score desc, name asc)."""
        self._experiments.get(run_id)  # raises NotFoundError for unknown runs
        unknown = [e.service for e in payload.entries if not self._catalog.exists(e.service)]
        if unknown:
            raise DomainValidationError(
                "Ranking contains unknown services.", details={"services": unknown}
            )
        ordered = sorted(payload.entries, key=lambda e: (-e.score, e.service))
        rows = [(entry.service, entry.score, rank) for rank, entry in enumerate(ordered, start=1)]
        self._repo.replace(
            run_id=run_id,
            model_name=payload.model_name,
            rows=rows,
            created_at=datetime.now(UTC),
        )
        logger.info(
            "Stored ranking for %s by %s (%d services)", run_id, payload.model_name, len(rows)
        )
        return self.get(run_id, payload.model_name)

    def get(self, run_id: str, model_name: str | None = None) -> RankingOut:
        """Return a stored ranking (latest model unless ``model_name`` is given)."""
        self._experiments.get(run_id)
        models = self._repo.model_names(run_id)
        if not models:
            raise NotFoundError(f"No ranking stored for run '{run_id}' yet.")
        chosen = model_name or models[0]
        if chosen not in models:
            raise NotFoundError(
                f"Run '{run_id}' has no ranking from model '{chosen}'.",
                details={"available_models": models},
            )
        rows = self._repo.for_run(run_id, chosen)
        return RankingOut(
            run_id=run_id,
            model_name=chosen,
            available_models=models,
            generated_at=max(row.created_at for row in rows),
            entries=[RankingEntryOut(rank=r.rank, service=r.service, score=r.score) for r in rows],
        )
