import html
import re
from html.parser import HTMLParser
from typing import Any
from urllib.parse import quote_plus

import feedparser
import httpx

from app.connectors.base import BaseConnector


class _TextExtractor(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.parts: list[str] = []

    def handle_data(self, data: str) -> None:
        self.parts.append(data)


def _clean_html(value: str) -> str:
    if not value:
        return ""
    decoded = value
    for _ in range(2):
        decoded = html.unescape(decoded)
    parser = _TextExtractor()
    parser.feed(decoded)
    text = " ".join(parser.parts).replace("\xa0", " ")
    return re.sub(r"\s+", " ", text).strip()


class GoogleNewsConnector(BaseConnector):
    name = "google"

    def search(self, entity: str, interpretation: dict[str, Any]) -> dict[str, Any]:
        feed_url = (
            "https://news.google.com/rss/search"
            f"?q={quote_plus(entity)}&hl=en-US&gl=US&ceid=US:en"
        )
        try:
            response = httpx.get(feed_url, timeout=15, follow_redirects=True)
            response.raise_for_status()
        except httpx.HTTPError as exc:
            return {
                "items": [],
                "status": "error",
                "reason": f"Google News RSS request failed: {type(exc).__name__}",
            }

        feed = feedparser.parse(response.content)
        if getattr(feed, "bozo", False) and not feed.entries:
            return {
                "items": [],
                "status": "error",
                "reason": "Google News RSS returned an unreadable feed.",
            }

        items = []
        for entry in feed.entries[:50]:
            source = entry.get("source")
            title = _clean_html(entry.get("title", ""))
            summary = _clean_html(entry.get("summary", ""))
            content = title if not summary or summary == title else f"{title}\n{summary}"
            items.append(self.normalize(
                entity=entity,
                author=source.get("title") if isinstance(source, dict) else None,
                content=content.strip(),
                url=entry.get("link", ""),
                published_at=entry.get("published"),
                source_type="news",
                metadata={"feed": "Google News RSS"},
            ))

        return {"items": items, "status": "connected", "reason": None}
