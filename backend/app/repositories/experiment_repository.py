"""Data access for experiments."""

from sqlalchemy import func, select

from app.db.models import ExperimentORM
from app.domain.constants import RUN_ID_DIGITS, RUN_ID_PREFIX
from app.domain.enums import ExperimentStatus, FaultType
from app.repositories.base import BaseRepository


class ExperimentRepository(BaseRepository[ExperimentORM]):
    """Queries on the ``experiments`` table."""

    model = ExperimentORM

    def list_page(
        self,
        *,
        skip: int,
        limit: int,
        status: ExperimentStatus | None = None,
        fault_type: FaultType | None = None,
        target_service: str | None = None,
    ) -> tuple[list[ExperimentORM], int]:
        """Return a page of experiments (newest first) and the total match count."""
        stmt = select(ExperimentORM)
        if status is not None:
            stmt = stmt.where(ExperimentORM.status == status)
        if fault_type is not None:
            stmt = stmt.where(ExperimentORM.fault_type == fault_type)
        if target_service:
            stmt = stmt.where(ExperimentORM.target_service == target_service)
        total = self.session.scalar(select(func.count()).select_from(stmt.subquery())) or 0
        order = (ExperimentORM.created_at.desc(), ExperimentORM.run_id.desc())
        rows = self.session.scalars(stmt.order_by(*order).offset(skip).limit(limit)).all()
        return list(rows), total

    def recent(self, limit: int) -> list[ExperimentORM]:
        """Return the newest experiments."""
        stmt = select(ExperimentORM).order_by(
            ExperimentORM.created_at.desc(), ExperimentORM.run_id.desc()
        )
        return list(self.session.scalars(stmt.limit(limit)).all())

    def next_run_id(self) -> str:
        """Return the next free run id in the contract format (R0001, R0002, ...)."""
        latest = self.session.scalar(select(func.max(ExperimentORM.run_id)))
        number = int(latest[len(RUN_ID_PREFIX) :]) + 1 if latest else 1
        return f"{RUN_ID_PREFIX}{number:0{RUN_ID_DIGITS}d}"

    def count_by_status(self) -> dict[ExperimentStatus, int]:
        """Return the number of experiments per status (all statuses present)."""
        counts = dict.fromkeys(ExperimentStatus, 0)
        rows = self.session.execute(
            select(ExperimentORM.status, func.count()).group_by(ExperimentORM.status)
        ).all()
        for status, total in rows:
            counts[status] = total
        return counts
