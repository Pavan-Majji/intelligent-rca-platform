"""Business logic for the service catalogue."""

from app.core.exceptions import NotFoundError
from app.db.models import ServiceORM
from app.repositories.service_repository import ServiceRepository


class ServiceCatalogService:
    """Read access to the services of the target system."""

    def __init__(self, repo: ServiceRepository) -> None:
        self._repo = repo

    def list_page(
        self, *, skip: int, limit: int, search: str | None
    ) -> tuple[list[ServiceORM], int]:
        return self._repo.list_page(skip=skip, limit=limit, search=search)

    def get(self, name: str) -> ServiceORM:
        service = self._repo.get(name)
        if service is None:
            raise NotFoundError(f"Service '{name}' does not exist.")
        return service

    def exists(self, name: str) -> bool:
        return self._repo.exists(name)
