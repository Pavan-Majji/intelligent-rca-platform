"""Data access for rankings."""

from datetime import datetime

from sqlalchemy import delete, func, select

from app.db.models import RankingORM
from app.repositories.base import BaseRepository


class RankingRepository(BaseRepository[RankingORM]):
    """Queries on the ``rankings`` table."""

    model = RankingORM

    def replace(
        self,
        *,
        run_id: str,
        model_name: str,
        rows: list[tuple[str, float, int]],
        created_at: datetime,
    ) -> list[RankingORM]:
        """Replace the ranking of one (run, model). ``rows`` = (service, score, rank)."""
        self.session.execute(
            delete(RankingORM).where(
                RankingORM.run_id == run_id, RankingORM.model_name == model_name
            )
        )
        entities = [
            RankingORM(
                run_id=run_id,
                model_name=model_name,
                service=service,
                score=score,
                rank=rank,
                created_at=created_at,
            )
            for service, score, rank in rows
        ]
        self.session.add_all(entities)
        self.session.flush()
        return entities

    def model_names(self, run_id: str) -> list[str]:
        """Models that have a stored ranking for this run, newest first."""
        stmt = (
            select(RankingORM.model_name, func.max(RankingORM.created_at).label("latest"))
            .where(RankingORM.run_id == run_id)
            .group_by(RankingORM.model_name)
            .order_by(func.max(RankingORM.created_at).desc(), RankingORM.model_name)
        )
        return [name for name, _ in self.session.execute(stmt).all()]

    def for_run(self, run_id: str, model_name: str) -> list[RankingORM]:
        """Return ranking rows ordered by rank."""
        stmt = (
            select(RankingORM)
            .where(RankingORM.run_id == run_id, RankingORM.model_name == model_name)
            .order_by(RankingORM.rank)
        )
        return list(self.session.scalars(stmt).all())

    def count_runs_with_ranking(self) -> int:
        """Number of distinct runs that have at least one ranking."""
        return self.session.scalar(select(func.count(func.distinct(RankingORM.run_id)))) or 0
