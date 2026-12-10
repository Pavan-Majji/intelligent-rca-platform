"""Service catalogue schemas."""

from app.domain.enums import ServiceKind
from app.schemas.common import ORMSchema


class ServiceOut(ORMSchema):
    name: str
    kind: ServiceKind
    language: str | None = None
    description: str | None = None
    calls: list[str] = []
