from types import SimpleNamespace

import httpx

from app.connectors import google_news
from app.connectors.google_news import GoogleNewsConnector


def test_google_news_normalizes_rss_results(monkeypatch):
    class Response:
        content = b"<rss />"

        def raise_for_status(self):
            return None

    monkeypatch.setattr(google_news.httpx, "get", lambda *args, **kwargs: Response())
    monkeypatch.setattr(
        google_news.feedparser,
        "parse",
        lambda content: SimpleNamespace(
            bozo=False,
            entries=[{
                "title": "News headline",
                "summary": "Article summary",
                "link": "https://news.example/article",
                "published": "Mon, 15 Dec 2026 10:00:00 GMT",
                "source": {"title": "Example News"},
            }],
        ),
    )

    result = GoogleNewsConnector().search("OpenAI", {})

    assert result["status"] == "connected"
    assert len(result["items"]) == 1
    item = result["items"][0]
    assert item["platform"] == "google"
    assert item["author"] == "Example News"
    assert item["content"] == "News headline\nArticle summary"
    assert item["url"] == "https://news.example/article"
    assert item["platform_metadata"]["feed"] == "Google News RSS"


def test_google_news_removes_escaped_html_from_title_and_summary(monkeypatch):
    class Response:
        content = b"<rss />"

        def raise_for_status(self):
            return None

    monkeypatch.setattr(google_news.httpx, "get", lambda *args, **kwargs: Response())
    monkeypatch.setattr(
        google_news.feedparser,
        "parse",
        lambda content: SimpleNamespace(
            bozo=False,
            entries=[{
                "title": "Headline &lt;a href=&quot;https://example.com&quot;&gt;linked&lt;/a&gt;",
                "summary": (
                    "Headline <a href=\"https://example.com\">linked</a>"
                    "&nbsp;&nbsp;<font color=\"#666\">Publisher</font>"
                ),
                "link": "https://news.example/article",
                "published": None,
                "source": {"title": "Example News"},
            }],
        ),
    )

    result = GoogleNewsConnector().search("OpenAI", {})

    assert result["items"][0]["content"] == "Headline linked\nHeadline linked Publisher"
    assert "<a" not in result["items"][0]["content"]
    assert "&nbsp;" not in result["items"][0]["content"]


def test_google_news_reports_upstream_errors(monkeypatch):
    def fail_request(*args, **kwargs):
        raise httpx.ConnectError("upstream unavailable")

    monkeypatch.setattr(google_news.httpx, "get", fail_request)

    result = GoogleNewsConnector().search("OpenAI", {})

    assert result["status"] == "error"
    assert result["items"] == []
    assert "ConnectError" in result["reason"]
