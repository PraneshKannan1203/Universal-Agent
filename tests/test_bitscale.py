from app.config import settings
from app.connectors import bitscale
from app.connectors.bitscale import BitScaleConnector


class Response:
    def __init__(self, status_code, payload):
        self.status_code = status_code
        self.payload = payload

    def json(self):
        return self.payload


def test_bitscale_reports_missing_paid_api_configuration(monkeypatch):
    monkeypatch.setattr(settings, "bitscale_api_key", "")

    result = BitScaleConnector().search("OpenAI", {})

    assert result["status"] == "not_configured"
    assert result["items"] == []


def test_bitscale_search_normalizes_linkedin_engagement_rows(monkeypatch):
    monkeypatch.setattr(settings, "bitscale_api_key", "test-key")
    request = {}

    def post(url, **kwargs):
        request.update(url=url, **kwargs)
        return Response(200, {
            "status": "completed",
            "result": {
                "rows": [
                    {
                        "id": "comment-1",
                        "name": "Jane Doe",
                        "type": "comment",
                        "text": "Great product.",
                        "keyword": "OpenAI",
                        "postUrl": "https://www.linkedin.com/posts/example-post",
                        "profile": "https://www.linkedin.com/in/jane-doe",
                    },
                    {
                        "name": "John Smith",
                        "type": "reaction",
                        "reactionType": "like",
                        "keyword": "OpenAI",
                        "postUrl": "https://www.linkedin.com/posts/example-post",
                        "profile": "https://www.linkedin.com/in/john-smith",
                    },
                ],
            },
        })

    monkeypatch.setattr(bitscale.httpx, "post", post)

    result = BitScaleConnector().search("OpenAI", {"date_range": "last_7_days"})

    assert request["url"].endswith("/sources/linkedinPeopleFromKeywords/search")
    assert request["headers"]["X-API-KEY"] == "test-key"
    assert request["json"]["filters"] == {"postKeywords": ["OpenAI"], "timeFrame": "7d"}
    assert request["json"]["limit"] == 25
    assert result["status"] == "connected"
    assert len(result["items"]) == 2
    comment, reaction = result["items"]
    assert comment["source_type"] == "engagement_signal"
    assert comment["content"] == "Great product."
    assert comment["platform_metadata"]["comment_text_available"] is True
    assert reaction["author"] == "John Smith"
    assert reaction["platform_metadata"]["reaction_type"] == "like"
    assert reaction["platform_metadata"]["comment_text_available"] is False


def test_bitscale_polls_asynchronous_search(monkeypatch):
    monkeypatch.setattr(settings, "bitscale_api_key", "test-key")
    monkeypatch.setattr(
        bitscale.httpx,
        "post",
        lambda *args, **kwargs: Response(202, {"run_id": "run-123", "status": "running"}),
    )
    polls = []

    def get(url, **kwargs):
        polls.append(url)
        return Response(200, {
            "status": "completed",
            "result": {"rows": []},
        })

    monkeypatch.setattr(bitscale.httpx, "get", get)
    monkeypatch.setattr(bitscale.time, "sleep", lambda _: None)

    result = BitScaleConnector().search("OpenAI", {})

    assert result["status"] == "connected"
    assert polls == ["https://api.bitscale.ai/api/v1/sources/runs/run-123"]


def test_bitscale_reports_insufficient_credits(monkeypatch):
    monkeypatch.setattr(settings, "bitscale_api_key", "test-key")
    monkeypatch.setattr(
        bitscale.httpx,
        "post",
        lambda *args, **kwargs: Response(402, {}),
    )

    result = BitScaleConnector().search("OpenAI", {})

    assert result["status"] == "error"
    assert result["items"] == []
    assert "insufficient credits" in result["reason"]
