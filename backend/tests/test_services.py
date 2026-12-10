from fastapi.testclient import TestClient


def test_list_services_is_seeded_and_sorted(client: TestClient):
    body = client.get("/api/v1/services?limit=100").json()
    names = [s["name"] for s in body["items"]]
    assert body["total"] == len(names) == 18
    assert names == sorted(names)


def test_list_services_pagination(client: TestClient):
    body = client.get("/api/v1/services?skip=2&limit=3").json()
    assert len(body["items"]) == 3
    assert body["skip"] == 2 and body["limit"] == 3 and body["total"] == 18


def test_search_is_case_insensitive(client: TestClient):
    body = client.get("/api/v1/services?q=CART").json()
    assert {s["name"] for s in body["items"]} == {"cart", "valkey-cart"}


def test_get_service_and_not_found(client: TestClient):
    assert client.get("/api/v1/services/checkout").json()["language"] == "Go"
    response = client.get("/api/v1/services/nope")
    assert response.status_code == 404
    assert response.json()["error"]["code"] == "not_found"


def test_invalid_pagination_is_rejected(client: TestClient):
    assert client.get("/api/v1/services?limit=0").status_code == 422
    assert client.get("/api/v1/services?limit=1000").status_code == 422
    assert client.get("/api/v1/services?skip=-1").status_code == 422
