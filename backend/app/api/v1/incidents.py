"""Root-cause ranking endpoints."""

from typing import Annotated

from fastapi import APIRouter, Path, Query, status

from app.api.deps import RankingServiceDep
from app.domain.constants import RUN_ID_PATTERN
from app.schemas.common import ErrorResponse
from app.schemas.ranking import RankingIngest, RankingOut

router = APIRouter(prefix="/incidents", tags=["incidents"])

RunId = Annotated[str, Path(pattern=RUN_ID_PATTERN, examples=["R0001"])]


@router.get(
    "/{run_id}/ranking",
    response_model=RankingOut,
    summary="Ranked root causes of a run",
    responses={404: {"model": ErrorResponse}},
)
def get_ranking(
    run_id: RunId,
    service: RankingServiceDep,
    model: Annotated[str | None, Query(max_length=64, description="Model name")] = None,
) -> RankingOut:
    """Return the ranking of the latest model, or of ``?model=`` when given."""
    return service.get(run_id, model)


@router.post(
    "/{run_id}/ranking",
    response_model=RankingOut,
    status_code=status.HTTP_201_CREATED,
    summary="Store a model ranking for a run",
    responses={404: {"model": ErrorResponse}, 422: {"model": ErrorResponse}},
)
def store_ranking(run_id: RunId, body: RankingIngest, service: RankingServiceDep) -> RankingOut:
    """Used by the ML pipeline. Ranks are computed from the scores; an existing
    ranking of the same (run, model) is replaced."""
    return service.store(run_id, body)
