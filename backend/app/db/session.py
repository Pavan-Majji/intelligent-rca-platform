"""Database engine and session management."""

from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

from sqlalchemy import Engine, create_engine, text
from sqlalchemy.engine import make_url
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.db.base import Base


class DatabaseManager:
    """Owns the engine and hands out sessions.

    One instance is created at application start-up and stored in
    ``app.state.db``. Tests create their own instance with an in-memory database.
    """

    def __init__(self, url: str, *, echo: bool = False) -> None:
        self._url = make_url(url)
        self._engine = self._create_engine(echo)
        self._session_factory = sessionmaker(
            bind=self._engine, autoflush=False, expire_on_commit=False
        )

    def _create_engine(self, echo: bool) -> Engine:
        if self._url.get_backend_name() != "sqlite":
            return create_engine(self._url, echo=echo, pool_pre_ping=True)

        kwargs: dict = {"connect_args": {"check_same_thread": False}}
        if self._url.database in (None, "", ":memory:"):
            kwargs["poolclass"] = StaticPool  # one shared connection for in-memory use
        else:
            Path(self._url.database).parent.mkdir(parents=True, exist_ok=True)
        return create_engine(self._url, echo=echo, **kwargs)

    @property
    def engine(self) -> Engine:
        return self._engine

    def create_all(self) -> None:
        """Create missing tables (use migrations once the schema is stable)."""
        Base.metadata.create_all(self._engine)

    @contextmanager
    def session(self) -> Iterator[Session]:
        """Yield a session; commit on success, roll back on error."""
        session = self._session_factory()
        try:
            yield session
            session.commit()
        except Exception:
            session.rollback()
            raise
        finally:
            session.close()

    def check(self) -> bool:
        """Return True when the database answers a trivial query."""
        try:
            with self._engine.connect() as connection:
                connection.execute(text("SELECT 1"))
            return True
        except Exception:
            return False

    def dispose(self) -> None:
        """Close all pooled connections."""
        self._engine.dispose()
