"""Service catalogue endpoints."""

from typing import Annotated

from fastapi import APIRouter, Query

from app.api.deps import CatalogDep, PaginationDep
from app.schemas.common import ErrorResponse, Page
from app.schemas.service import ServiceOut

router = APIRouter(prefix="/services", tags=["services"])


@router.get("", response_model=Page[ServiceOut], summary="List services")
def list_services(
    catalog: CatalogDep,
    page: PaginationDep,
    q: Annotated[str | None, Query(max_length=64, description="Name contains")] = None,
) -> Page[ServiceOut]:
    items, total = catalog.list_page(skip=page.skip, limit=page.limit, search=q)
    return Page[ServiceOut](
        items=[ServiceOut.model_validate(s) for s in items],
        total=total,
        skip=page.skip,
        limit=page.limit,
    )


@router.get(
    "/{name}",
    response_model=ServiceOut,
    summary="Get one service",
    responses={404: {"model": ErrorResponse}},
)
def get_service(name: str, catalog: CatalogDep) -> ServiceOut:
    return ServiceOut.model_validate(catalog.get(name))
