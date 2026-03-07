from fastapi.testclient import TestClient

from app.main import app


def test_health_endpoint():
    client = TestClient(app)
    resp = client.get("/health")
    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == "ok"


def test_predict_requires_api_key():
    client = TestClient(app)
    resp = client.post("/v1/logs/predict", json={"logs": [{"raw_log": "INFO service started"}]})
    assert resp.status_code == 401
