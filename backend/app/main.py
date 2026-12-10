"""Application entry point.

``create_app`` builds the FastAPI application and connects every module:
settings, logging, middleware, error handlers, database, HTTP client and the
versioned API router. Run with::

    uvicorn app.main:app --reload --port 8000
"""

import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from datetime import UTC, datetime

import httpx
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.router import api_router, probe_router
from app.core.config import Settings, get_settings
from app.core.error_handlers import register_error_handlers
from app.core.logging import configure_logging
from app.core.middleware import PROCESS_TIME_HEADER, REQUEST_ID_HEADER, RequestContextMiddleware
from app.db.seed import seed_services
from app.db.session import DatabaseManager

logger = logging.getLogger(__name__)


def create_app(settings: Settings | None = None) -> FastAPI:
    """Application factory (tests pass their own ``settings``)."""
    settings = settings or get_settings()
    configure_logging(settings.log_level)

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        # --- start-up: create shared resources ---
        db = DatabaseManager(settings.database_url, echo=settings.debug)
        db.create_all()
        if settings.seed_on_startup:
            with db.session() as session:
                logger.info("Seeded %d services", seed_services(session))
        app.state.db = db
        app.state.http_client = httpx.AsyncClient(timeout=settings.dependency_timeout_seconds)
        app.state.started_at = datetime.now(UTC)
        logger.info(
            "%s %s started (%s)", settings.app_name, settings.app_version, settings.environment
        )
        yield
        # --- shutdown: release them ---
        await app.state.http_client.aclose()
        db.dispose()

    app = FastAPI(
        title=settings.app_name,
        version=settings.app_version,
        description="Ranks the root cause of microservice failures and explains why.",
        lifespan=lifespan,
    )
    app.state.settings = settings

    app.add_middleware(RequestContextMiddleware)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_methods=["GET", "POST"],
        allow_headers=["*", REQUEST_ID_HEADER],
        expose_headers=[REQUEST_ID_HEADER, PROCESS_TIME_HEADER],
    )
    register_error_handlers(app)

    app.include_router(api_router, prefix=settings.api_prefix)
    app.include_router(probe_router)
    return app


app = create_app()
