"""FastAPI dependencies: how routers get settings, sessions and services.

Everything is resolved per request from ``app.state`` (filled at start-up in
``main.py``). Tests can replace any of these with ``app.dependency_overrides``.
"""

from collections.abc import Iterator
from dataclasses import dataclass
from datetime import datetime
from typing import Annotated

import httpx
from fastapi import Depends, Query, Request
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.db.session import DatabaseManager
from app.domain.constants import DEFAULT_PAGE_SIZE, MAX_PAGE_SIZE
from app.repositories.experiment_repository import ExperimentRepository
from app.repositories.ranking_repository import RankingRepository
from app.repositories.service_repository import ServiceRepository
from app.services.catalog_service import ServiceCatalogService
from app.services.dashboard_service import DashboardService
from app.services.experiment_service import ExperimentService
from app.services.health_service import HealthService, HttpDependencyProbe
from app.services.ranking_service import RankingService


def get_settings(request: Request) -> Settings:
    return request.app.state.settings


def get_db(request: Request) -> DatabaseManager:
    return request.app.state.db


def get_http_client(request: Request) -> httpx.AsyncClient:
    return request.app.state.http_client


def get_session(db: Annotated[DatabaseManager, Depends(get_db)]) -> Iterator[Session]:
    """One database session per request (commit on success, rollback on error)."""
    with db.session() as session:
        yield session


SettingsDep = Annotated[Settings, Depends(get_settings)]
SessionDep = Annotated[Session, Depends(get_session)]


def get_catalog_service(session: SessionDep) -> ServiceCatalogService:
    return ServiceCatalogService(ServiceRepository(session))


CatalogDep = Annotated[ServiceCatalogService, Depends(get_catalog_service)]


def get_experiment_service(session: SessionDep, catalog: CatalogDep) -> ExperimentService:
    return ExperimentService(ExperimentRepository(session), catalog)


ExperimentServiceDep = Annotated[ExperimentService, Depends(get_experiment_service)]


def get_ranking_service(
    session: SessionDep, experiments: ExperimentServiceDep, catalog: CatalogDep
) -> RankingService:
    return RankingService(RankingRepository(session), experiments, catalog)


RankingServiceDep = Annotated[RankingService, Depends(get_ranking_service)]


def get_dashboard_service(session: SessionDep) -> DashboardService:
    return DashboardService(
        ServiceRepository(session), ExperimentRepository(session), RankingRepository(session)
    )


DashboardServiceDep = Annotated[DashboardService, Depends(get_dashboard_service)]


def get_health_service(
    request: Request,
    settings: SettingsDep,
    db: Annotated[DatabaseManager, Depends(get_db)],
    client: Annotated[httpx.AsyncClient, Depends(get_http_client)],
) -> HealthService:
    started_at: datetime = request.app.state.started_at
    return HealthService(settings, db, HttpDependencyProbe(client), started_at)


HealthServiceDep = Annotated[HealthService, Depends(get_health_service)]


@dataclass(frozen=True)
class Pagination:
    """``?skip=0&limit=20`` query parameters, validated once for every list endpoint."""

    skip: int = Query(0, ge=0, description="Rows to skip")
    limit: int = Query(DEFAULT_PAGE_SIZE, ge=1, le=MAX_PAGE_SIZE, description="Page size")


PaginationDep = Annotated[Pagination, Depends()]
