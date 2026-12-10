"""Health endpoints."""

from fastapi import APIRouter, Response, status

from app.api.deps import HealthServiceDep
from app.schemas.health import LivenessResponse, ReadinessResponse

router = APIRouter(prefix="/health", tags=["health"])


@router.get("", response_model=LivenessResponse, summary="Liveness check")
def liveness(service: HealthServiceDep) -> LivenessResponse:
    """Is the process running? Does not touch any dependency."""
    return service.liveness()


@router.get(
    "/ready",
    response_model=ReadinessResponse,
    summary="Readiness check",
    responses={503: {"model": ReadinessResponse, "description": "Database is down"}},
)
async def readiness(service: HealthServiceDep, response: Response) -> ReadinessResponse:
    """Can the service do its work? Checks the database, Prometheus and Jaeger."""
    result = await service.readiness()
    if result.status == "unavailable":
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
    return result
