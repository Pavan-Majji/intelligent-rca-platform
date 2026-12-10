from fastapi.testclient import TestClient


def _payload(model="xgb_ranker", **scores):
    scores = scores or {"payment": 0.9, "cart": 0.4, "checkout": 0.6}
    return {"model_name": model, "entries": [{"service": s, "score": v} for s, v in scores.items()]}


def test_store_and_read_ranking(client: TestClient, create_experiment):
    create_experiment()
    response = client.post("/api/v1/incidents/R0001/ranking", json=_payload())
    assert response.status_code == 201
    entries = response.json()["entries"]
    assert [(e["rank"], e["service"]) for e in entries] == [
        (1, "payment"),
        (2, "checkout"),
        (3, "cart"),
    ]

    fetched = client.get("/api/v1/incidents/R0001/ranking").json()
    assert fetched["model_name"] == "xgb_ranker"
    assert fetched["available_models"] == ["xgb_ranker"]


def test_ties_are_broken_by_service_name(client: TestClient, create_experiment):
    create_experiment()
    body = client.post(
        "/api/v1/incidents/R0001/ranking", json=_payload(cart=0.5, ad=0.5, email=0.1)
    ).json()
    assert [e["service"] for e in body["entries"]] == ["ad", "cart", "email"]


def test_storing_again_replaces_the_ranking(client: TestClient, create_experiment):
    create_experiment()
    client.post("/api/v1/incidents/R0001/ranking", json=_payload())
    client.post("/api/v1/incidents/R0001/ranking", json=_payload(cart=1.0, payment=0.1))
    entries = client.get("/api/v1/incidents/R0001/ranking").json()["entries"]
    assert [e["service"] for e in entries] == ["cart", "payment"]


def test_select_between_models(client: TestClient, create_experiment):
    create_experiment()
    client.post("/api/v1/incidents/R0001/ranking", json=_payload("random_forest"))
    client.post("/api/v1/incidents/R0001/ranking", json=_payload("xgb_ranker", cart=1.0, ad=0.2))
    latest = client.get("/api/v1/incidents/R0001/ranking").json()
    assert latest["model_name"] == "xgb_ranker"
    assert set(latest["available_models"]) == {"random_forest", "xgb_ranker"}
    forest = client.get("/api/v1/incidents/R0001/ranking?model=random_forest").json()
    assert forest["entries"][0]["service"] == "payment"
    assert client.get("/api/v1/incidents/R0001/ranking?model=other").status_code == 404


def test_ranking_errors(client: TestClient, create_experiment):
    assert client.get("/api/v1/incidents/R0001/ranking").status_code == 404  # run missing
    create_experiment()
    assert client.get("/api/v1/incidents/R0001/ranking").status_code == 404  # no ranking yet
    assert client.post("/api/v1/incidents/R0009/ranking", json=_payload()).status_code == 404

    unknown = client.post("/api/v1/incidents/R0001/ranking", json=_payload(ghost=1.0))
    assert unknown.status_code == 422
    assert unknown.json()["error"]["details"] == {"services": ["ghost"]}

    duplicate = {"model_name": "m", "entries": [{"service": "cart", "score": 1}] * 2}
    assert client.post("/api/v1/incidents/R0001/ranking", json=duplicate).status_code == 422
    empty = {"model_name": "m", "entries": []}
    assert client.post("/api/v1/incidents/R0001/ranking", json=empty).status_code == 422
