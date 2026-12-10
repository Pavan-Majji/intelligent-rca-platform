"""Collects every versioned router into one ``api_router``.

To add a module: create ``api/v1/<name>.py`` with a ``router`` and include it here.
``main.py`` mounts ``api_router`` once under the API prefix.
"""

from fastapi import APIRouter

from app.api.v1 import dashboard, experiments, health, incidents, services

api_router = APIRouter()
api_router.include_router(health.router)
api_router.include_router(services.router)
api_router.include_router(experiments.router)
api_router.include_router(incidents.router)
api_router.include_router(dashboard.router)

# Same health endpoints without the version prefix, for Docker/Kubernetes probes.
probe_router = APIRouter(include_in_schema=False)
probe_router.include_router(health.router)
