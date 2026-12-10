from fastapi.testclient import TestClient


def test_run_ids_are_sequential(create_experiment):
    assert create_experiment()["run_id"] == "R0001"
    assert create_experiment()["run_id"] == "R0002"


def test_created_experiment_is_queued_with_utc_timestamp(create_experiment):
    body = create_experiment(target_service="payment", fault_type="service_crash")
    assert body["status"] == "queued"
    assert body["created_at"].endswith("Z") or body["created_at"].endswith("+00:00")
    assert body["started_at"] is None


def test_unknown_target_is_rejected(client: TestClient):
    response = client.post(
        "/api/v1/experiments/run",
        json={"fault_type": "network_delay", "target_service": "ghost", "duration_seconds": 60},
    )
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "validation_error"


def test_invalid_fault_type_and_duration_are_rejected(client: TestClient):
    base = {"target_service": "cart", "duration_seconds": 60}
    bad_fault = client.post("/api/v1/experiments/run", json={**base, "fault_type": "meteor"})
    assert bad_fault.status_code == 422
    assert bad_fault.json()["error"]["code"] == "request_validation_error"
    for seconds in (1, 99999):
        response = client.post(
            "/api/v1/experiments/run",
            json={
                "fault_type": "network_delay",
                "target_service": "cart",
                "duration_seconds": seconds,
            },
        )
        assert response.status_code == 422


def test_list_filters_and_order(client: TestClient, create_experiment):
    create_experiment(fault_type="network_delay", target_service="cart")
    create_experiment(fault_type="service_crash", target_service="payment")
    create_experiment(fault_type="network_delay", target_service="payment")

    everything = client.get("/api/v1/experiments").json()
    assert [e["run_id"] for e in everything["items"]] == ["R0003", "R0002", "R0001"]

    delayed = client.get("/api/v1/experiments?fault_type=network_delay").json()
    assert delayed["total"] == 2
    payment = client.get("/api/v1/experiments?target_service=payment").json()
    assert payment["total"] == 2
    assert client.get("/api/v1/experiments?status=completed").json()["total"] == 0
    assert client.get("/api/v1/experiments?status=bogus").status_code == 422


def test_get_experiment_and_errors(client: TestClient, create_experiment):
    create_experiment()
    assert client.get("/api/v1/experiments/R0001").json()["target_service"] == "cart"
    assert client.get("/api/v1/experiments/R9999").status_code == 404
    assert client.get("/api/v1/experiments/not-an-id").status_code == 422


def test_update_status_sets_timestamps(client: TestClient, create_experiment):
    from app.domain.enums import ExperimentStatus
    from app.repositories.experiment_repository import ExperimentRepository
    from app.repositories.service_repository import ServiceRepository
    from app.services.catalog_service import ServiceCatalogService
    from app.services.experiment_service import ExperimentService

    create_experiment()
    with client.app.state.db.session() as session:
        service = ExperimentService(
            ExperimentRepository(session), ServiceCatalogService(ServiceRepository(session))
        )
        assert service.update_status("R0001", ExperimentStatus.RUNNING).started_at is not None
        assert service.update_status("R0001", ExperimentStatus.COMPLETED).finished_at is not None
