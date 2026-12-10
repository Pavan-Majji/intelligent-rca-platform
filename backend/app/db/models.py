"""ORM models (tables)."""

from datetime import datetime

from sqlalchemy import JSON, Enum, Float, ForeignKey, Integer, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base
from app.db.types import UTCDateTime
from app.domain.enums import ExperimentStatus, FaultType, ServiceKind


def _enum(enum_cls: type) -> Enum:
    """Store enums as readable strings (not native database enums)."""
    return Enum(
        enum_cls,
        native_enum=False,
        length=32,
        values_callable=lambda e: [member.value for member in e],
    )


class ServiceORM(Base):
    """A service of the target system that can be a root cause."""

    __tablename__ = "services"

    name: Mapped[str] = mapped_column(String(64), primary_key=True)
    kind: Mapped[ServiceKind] = mapped_column(_enum(ServiceKind))
    language: Mapped[str | None] = mapped_column(String(32), nullable=True)
    description: Mapped[str | None] = mapped_column(String(255), nullable=True)
    calls: Mapped[list[str]] = mapped_column(JSON, default=list)


class ExperimentORM(Base):
    """One fault-injection run (folder ``runs/<run_id>``)."""

    __tablename__ = "experiments"

    run_id: Mapped[str] = mapped_column(String(16), primary_key=True)
    fault_type: Mapped[FaultType] = mapped_column(_enum(FaultType), index=True)
    target_service: Mapped[str] = mapped_column(ForeignKey("services.name"), index=True)
    duration_seconds: Mapped[int] = mapped_column(Integer)
    status: Mapped[ExperimentStatus] = mapped_column(_enum(ExperimentStatus), index=True)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime, index=True)
    started_at: Mapped[datetime | None] = mapped_column(UTCDateTime, nullable=True)
    finished_at: Mapped[datetime | None] = mapped_column(UTCDateTime, nullable=True)


class RankingORM(Base):
    """One row of a model's ranking for a run (contract: run_id, service, score, rank)."""

    __tablename__ = "rankings"
    __table_args__ = (UniqueConstraint("run_id", "model_name", "service", name="uq_ranking_row"),)

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    run_id: Mapped[str] = mapped_column(ForeignKey("experiments.run_id"), index=True)
    model_name: Mapped[str] = mapped_column(String(64))
    service: Mapped[str] = mapped_column(ForeignKey("services.name"))
    score: Mapped[float] = mapped_column(Float)
    rank: Mapped[int] = mapped_column(Integer)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime)
