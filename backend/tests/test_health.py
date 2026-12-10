import httpx
from fastapi.testclient import TestClient

from tests.conftest import mock_transport


def test_liveness_ok(client: TestClient):
    body = client.get("/api/v1/health").json()
    assert body["status"] == "ok"
    assert body["version"]
    assert body["uptime_seconds"] >= 0


def test_probe_routes_exist_without_prefix_and_are_hidden_from_docs(client: TestClient):
    assert client.get("/health").status_code == 200
    assert client.get("/health/ready").status_code == 200
    assert "/health" not in client.get("/openapi.json").json()["paths"]


def test_readiness_ready_when_all_up(client: TestClient):
    body = client.get("/api/v1/health/ready").json()
    assert body["status"] == "ready"
    assert {c["name"] for c in body["checks"]} == {"database", "prometheus", "jaeger"}


def test_readiness_degraded_when_optional_dependency_down(client: TestClient):
    client.app.state.http_client = httpx.AsyncClient(transport=mock_transport(prometheus=None))
    response = client.get("/api/v1/health/ready")
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "degraded"
    prometheus = next(c for c in body["checks"] if c["name"] == "prometheus")
    assert prometheus["status"] == "down"


def test_readiness_unavailable_when_database_down(client: TestClient, monkeypatch):
    monkeypatch.setattr(client.app.state.db, "check", lambda: False)
    response = client.get("/api/v1/health/ready")
    assert response.status_code == 503
    assert response.json()["status"] == "unavailable"


def test_server_error_from_dependency_counts_as_down(client: TestClient):
    client.app.state.http_client = httpx.AsyncClient(transport=mock_transport(jaeger=500))
    body = client.get("/api/v1/health/ready").json()
    jaeger = next(c for c in body["checks"] if c["name"] == "jaeger")
    assert jaeger["status"] == "down" and jaeger["detail"] == "HTTP 500"
