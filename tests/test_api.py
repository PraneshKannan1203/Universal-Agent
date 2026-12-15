from fastapi.testclient import TestClient

from app.main import app


client = TestClient(app)


def test_health():
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_platforms():
    response = client.get("/api/platforms")
    assert response.status_code == 200
    names = {platform["name"] for platform in response.json()["platforms"]}
    assert {"reddit", "x", "instagram", "linkedin", "youtube", "google", "web"} == names


def test_create_search_validation():
    response = client.post("/api/search", json={"query": "x"})
    assert response.status_code == 422


def test_create_search_and_status():
    response = client.post("/api/search", json={
        "query": "What are people saying about OpenAI?",
        "platforms": ["web"],
    })
    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] in {"queued", "running", "completed"}
    status_response = client.get(f"/api/search/{payload['search_id']}")
    assert status_response.status_code == 200
