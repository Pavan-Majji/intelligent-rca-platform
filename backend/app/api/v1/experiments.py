"""Experiment endpoints."""

from typing import Annotated

from fastapi import APIRouter, Path, Query, status

from app.api.deps import ExperimentServiceDep, PaginationDep
from app.domain.constants import RUN_ID_PATTERN
from app.domain.enums import ExperimentStatus, FaultType
from app.schemas.common import ErrorResponse, Page
from app.schemas.experiment import ExperimentCreate, ExperimentOut

router = APIRouter(prefix="/experiments", tags=["experiments"])

RunId = Annotated[str, Path(pattern=RUN_ID_PATTERN, examples=["R0001"])]


@router.get("", response_model=Page[ExperimentOut], summary="List experiments (newest first)")
def list_experiments(
    service: ExperimentServiceDep,
    page: PaginationDep,
    status_filter: Annotated[ExperimentStatus | None, Query(alias="status")] = None,
    fault_type: FaultType | None = None,
    target_service: Annotated[str | None, Query(max_length=64)] = None,
) -> Page[ExperimentOut]:
    items, total = service.list_page(
        skip=page.skip,
        limit=page.limit,
        status=status_filter,
        fault_type=fault_type,
        target_service=target_service,
    )
    return Page[ExperimentOut](
        items=[ExperimentOut.model_validate(e) for e in items],
        total=total,
        skip=page.skip,
        limit=page.limit,
    )


@router.post(
    "/run",
    response_model=ExperimentOut,
    status_code=status.HTTP_202_ACCEPTED,
    summary="Queue a new experiment",
    responses={422: {"model": ErrorResponse}},
)
def run_experiment(body: ExperimentCreate, service: ExperimentServiceDep) -> ExperimentOut:
    """Register an experiment. The runner executes it asynchronously (status ``queued``)."""
    return ExperimentOut.model_validate(service.queue(body))


@router.get(
    "/{run_id}",
    response_model=ExperimentOut,
    summary="Get one experiment",
    responses={404: {"model": ErrorResponse}},
)
def get_experiment(run_id: RunId, service: ExperimentServiceDep) -> ExperimentOut:
    return ExperimentOut.model_validate(service.get(run_id))
