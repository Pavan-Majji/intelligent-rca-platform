"""Data access for services."""

from collections.abc import Mapping
from typing import Any

from sqlalchemy import func, select

from app.db.models import ServiceORM
from app.repositories.base import BaseRepository


class ServiceRepository(BaseRepository[ServiceORM]):
    """Queries on the ``services`` table."""

    model = ServiceORM

    def list_page(
        self, *, skip: int, limit: int, search: str | None = None
    ) -> tuple[list[ServiceORM], int]:
        """Return a page of services (sorted by name) and the total match count."""
        stmt = select(ServiceORM)
        if search:
            stmt = stmt.where(func.lower(ServiceORM.name).contains(search.lower()))
        total = self.session.scalar(select(func.count()).select_from(stmt.subquery())) or 0
        rows = self.session.scalars(stmt.order_by(ServiceORM.name).offset(skip).limit(limit)).all()
        return list(rows), total

    def exists(self, name: str) -> bool:
        """True when a service with this name exists."""
        return self.get(name) is not None

    def upsert(self, data: Mapping[str, Any]) -> ServiceORM:
        """Create the service, or update it when it already exists."""
        entity = self.get(data["name"])
        if entity is None:
            return self.add(
                ServiceORM(
                    name=data["name"],
                    kind=data["kind"],
                    language=data.get("language"),
                    description=data.get("description"),
                    calls=list(data.get("calls", [])),
                )
            )
        entity.kind = data["kind"]
        entity.language = data.get("language")
        entity.description = data.get("description")
        entity.calls = list(data.get("calls", []))
        self.session.flush()
        return entity
