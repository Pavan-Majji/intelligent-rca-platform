"""Business logic for experiments."""

import logging
from datetime import UTC, datetime

from sqlalchemy.exc import IntegrityError

from app.core.exceptions import ConflictError, DomainValidationError, NotFoundError
from app.db.models import ExperimentORM
from app.domain.enums import ExperimentStatus, FaultType
from app.repositories.experiment_repository import ExperimentRepository
from app.schemas.experiment import ExperimentCreate
from app.services.catalog_service import ServiceCatalogService

logger = logging.getLogger(__name__)

_MAX_ID_ATTEMPTS = 3


class ExperimentService:
    """Creates, lists and updates experiments."""

    def __init__(self, repo: ExperimentRepository, catalog: ServiceCatalogService) -> None:
        self._repo = repo
        self._catalog = catalog

    def list_page(
        self,
        *,
        skip: int,
        limit: int,
        status: ExperimentStatus | None,
        fault_type: FaultType | None,
        target_service: str | None,
    ) -> tuple[list[ExperimentORM], int]:
        return self._repo.list_page(
            skip=skip,
            limit=limit,
            status=status,
            fault_type=fault_type,
            target_service=target_service,
        )

    def get(self, run_id: str) -> ExperimentORM:
        experiment = self._repo.get(run_id)
        if experiment is None:
            raise NotFoundError(f"Experiment '{run_id}' does not exist.")
        return experiment

    def queue(self, request: ExperimentCreate) -> ExperimentORM:
        """Register a new experiment with status ``queued``.

        The experiment runner (added later) picks queued experiments up and
        moves them through ``running`` to ``completed`` or ``failed``.
        """
        if not self._catalog.exists(request.target_service):
            raise DomainValidationError(
                f"Unknown target service '{request.target_service}'.",
                details={"field": "target_service"},
            )
        for attempt in range(1, _MAX_ID_ATTEMPTS + 1):
            try:
                experiment = self._repo.add(
                    ExperimentORM(
                        run_id=self._repo.next_run_id(),
                        fault_type=request.fault_type,
                        target_service=request.target_service,
                        duration_seconds=request.duration_seconds,
                        status=ExperimentStatus.QUEUED,
                        created_at=datetime.now(UTC),
                    )
                )
            except IntegrityError:
                self._repo.session.rollback()
                logger.warning("Run id collision (attempt %d); retrying", attempt)
                continue
            logger.info("Queued experiment %s", experiment.run_id)
            return experiment
        raise ConflictError("Could not allocate a run id; please retry.")

    def update_status(self, run_id: str, status: ExperimentStatus) -> ExperimentORM:
        """Move an experiment to a new status and stamp the matching time."""
        experiment = self.get(run_id)
        now = datetime.now(UTC)
        experiment.status = status
        if status is ExperimentStatus.RUNNING:
            experiment.started_at = now
        elif status in (ExperimentStatus.COMPLETED, ExperimentStatus.FAILED):
            experiment.finished_at = now
        self._repo.session.flush()
        return experiment
