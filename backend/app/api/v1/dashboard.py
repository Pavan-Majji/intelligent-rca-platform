"""Dashboard endpoint."""

from fastapi import APIRouter

from app.api.deps import DashboardServiceDep
from app.schemas.dashboard import DashboardSummary

router = APIRouter(prefix="/dashboard", tags=["dashboard"])


@router.get("/summary", response_model=DashboardSummary, summary="Numbers for the dashboard")
def get_summary(service: DashboardServiceDep) -> DashboardSummary:
    return service.summary()
