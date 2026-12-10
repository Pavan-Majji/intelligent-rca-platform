"""Shared fixtures: every test gets a fresh app with an in-memory database."""

from collections.abc import Iterator

import httpx
import pytest
from fastapi.testclient import TestClient

from app.core.config import Settings
from app.main import create_app


def make_settings(**overrides) -> Settings:
    base = {
        "environment": "testing",
        "database_url": "sqlite://",  # in-memory
        "seed_on_startup": True,
        "log_level": "WARNING",
    }
    return Settings(_env_file=None, **{**base, **overrides})


def mock_transport(
    *, prometheus: int | None = 200, jaeger: int | None = 200
) -> httpx.MockTransport:
    """Fake Prometheus/Jaeger; ``None`` makes the call fail like a refused connection."""

    def handler(request: httpx.Request) -> httpx.Response:
        status = prometheus if request.url.port == 9090 else jaeger
        if status is None:
            raise httpx.ConnectError("refused", request=request)
        return httpx.Response(status)

    return httpx.MockTransport(handler)


@pytest.fixture
def client() -> Iterator[TestClient]:
    app = create_app(make_settings())
    with TestClient(app) as test_client:
        app.state.http_client = httpx.AsyncClient(transport=mock_transport())
        yield test_client


@pytest.fixture
def create_experiment(client: TestClient):
    """Helper that queues an experiment and returns its JSON."""

    def _create(**body) -> dict:
        payload = {"fault_type": "network_delay", "target_service": "cart", "duration_seconds": 60}
        response = client.post("/api/v1/experiments/run", json={**payload, **body})
        assert response.status_code == 202, response.text
        return response.json()

    return _create
