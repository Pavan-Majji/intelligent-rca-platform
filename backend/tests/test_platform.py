"""Cross-cutting behaviour: dashboard, error format, headers, CORS."""

from fastapi.testclient import TestClient


def test_dashboard_summary(client: TestClient, create_experiment):
    empty = client.get("/api/v1/dashboard/summary").json()
    assert empty["services_total"] == 18
    assert empty["experiments_total"] == 0
    assert empty["experiments_by_status"] == {
        "queued": 0,
        "running": 0,
        "completed": 0,
        "failed": 0,
    }

    create_experiment()
    create_experiment()
    client.post(
        "/api/v1/incidents/R0001/ranking",
        json={"model_name": "m", "entries": [{"service": "cart", "score": 1.0}]},
    )
    body = client.get("/api/v1/dashboard/summary").json()
    assert body["experiments_total"] == 2
    assert body["experiments_by_status"]["queued"] == 2
    assert body["runs_with_ranking"] == 1
    assert [e["run_id"] for e in body["recent_experiments"]] == ["R0002", "R0001"]


def test_every_response_has_request_id_and_timing(client: TestClient):
    response = client.get("/api/v1/health", headers={"X-Request-ID": "abc123"})
    assert response.headers["x-request-id"] == "abc123"
    assert float(response.headers["x-process-time-ms"]) >= 0


def test_error_body_has_standard_shape(client: TestClient):
    response = client.get("/api/v1/services/nope", headers={"X-Request-ID": "trace-1"})
    error = response.json()["error"]
    assert set(error) == {"code", "message", "details", "request_id"}
    assert error["request_id"] == "trace-1"


def test_unknown_route_uses_standard_error(client: TestClient):
    response = client.get("/api/v1/nothing-here")
    assert response.status_code == 404
    assert response.json()["error"]["code"] == "http_404"


def test_cors_allows_vite_dev_server_only(client: TestClient):
    ok = client.get("/api/v1/health", headers={"Origin": "http://localhost:5173"})
    assert ok.headers["access-control-allow-origin"] == "http://localhost:5173"
    other = client.get("/api/v1/health", headers={"Origin": "http://evil.example"})
    assert "access-control-allow-origin" not in other.headers


def test_openapi_lists_all_modules(client: TestClient):
    paths = client.get("/openapi.json").json()["paths"]
    for expected in (
        "/api/v1/health",
        "/api/v1/health/ready",
        "/api/v1/services",
        "/api/v1/services/{name}",
        "/api/v1/experiments",
        "/api/v1/experiments/run",
        "/api/v1/experiments/{run_id}",
        "/api/v1/incidents/{run_id}/ranking",
        "/api/v1/dashboard/summary",
    ):
        assert expected in paths
