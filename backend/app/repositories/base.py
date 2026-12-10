"""Generic repository: the only place that talks to SQLAlchemy sessions."""

from typing import Generic, TypeVar

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.db.base import Base

ModelT = TypeVar("ModelT", bound=Base)


class BaseRepository(Generic[ModelT]):  # noqa: UP046 - explicit Generic keeps older tooling happy
    """Common read helpers for one ORM model."""

    model: type[ModelT]

    def __init__(self, session: Session) -> None:
        self.session = session

    def get(self, key: object) -> ModelT | None:
        """Return one row by primary key, or None."""
        return self.session.get(self.model, key)

    def count(self) -> int:
        """Return the number of rows in the table."""
        return self.session.scalar(select(func.count()).select_from(self.model)) or 0

    def add(self, entity: ModelT) -> ModelT:
        """Insert a row and flush so database errors surface immediately."""
        self.session.add(entity)
        self.session.flush()
        return entity
