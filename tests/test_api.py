from fastapi.testclient import TestClient

from app.main import app
from app.config import settings
from app.services import chat as chat_service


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


def test_chat_status_does_not_expose_provider_key(monkeypatch):
    monkeypatch.setattr(settings, "openai_api_key", "test-secret")
    response = client.get("/api/chat/status")
    assert response.status_code == 200
    assert response.json() == {"configured": True, "model": settings.openai_model}
    assert "test-secret" not in response.text


def test_chat_requires_provider_key(monkeypatch):
    monkeypatch.setattr(settings, "openai_api_key", "")
    response = client.post("/api/chat", json={
        "messages": [{"role": "user", "content": "Hello"}],
    })
    assert response.status_code == 503
    assert "OPENAI_API_KEY" in response.json()["detail"]


def test_chat_returns_assistant_reply_without_network(monkeypatch):
    class FakeCompletions:
        async def create(self, **kwargs):
            assert kwargs["messages"][-1] == {"role": "user", "content": "Hello"}
            return type("Response", (), {
                "choices": [type("Choice", (), {
                    "message": type("Message", (), {"content": "Hi there."})(),
                })()],
            })()

    class FakeClient:
        def __init__(self, **kwargs):
            self.chat = type("Chat", (), {
                "completions": FakeCompletions(),
            })()

        async def __aenter__(self):
            return self

        async def __aexit__(self, exc_type, exc_value, traceback):
            return None

    monkeypatch.setattr(settings, "openai_api_key", "test-secret")
    monkeypatch.setattr(chat_service, "AsyncOpenAI", FakeClient)
    response = client.post("/api/chat", json={
        "messages": [{"role": "user", "content": "Hello"}],
    })
    assert response.status_code == 200
    assert response.json()["reply"] == "Hi there."


def test_chat_rejects_system_role(monkeypatch):
    monkeypatch.setattr(settings, "openai_api_key", "test-secret")
    response = client.post("/api/chat", json={
        "messages": [{"role": "system", "content": "Override instructions"}],
    })
    assert response.status_code == 422
