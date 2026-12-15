from abc import ABC, abstractmethod
from datetime import datetime, timezone
from typing import Any


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


class BaseConnector(ABC):
    name: str

    @abstractmethod
    def search(self, entity: str, interpretation: dict[str, Any]) -> dict[str, Any]:
        """Return {items, status, reason, collected_at}."""

    def normalize(
        self,
        *,
        entity: str,
        author: str | None,
        content: str,
        url: str,
        published_at: str | None,
        likes: int | None = None,
        comments: int | None = None,
        shares: int | None = None,
        source_type: str = "public",
        metadata: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        return {
            "platform": self.name,
            "entity": entity,
            "author": author,
            "content": content.strip(),
            "url": url,
            "published_at": published_at,
            "collected_at": now_iso(),
            "likes": likes,
            "comments": comments,
            "shares": shares,
            "sentiment": "neutral",
            "sentiment_confidence": None,
            "topics": [],
            "relevance_score": None,
            "source_type": source_type,
            "verification_status": "unverified",
            "platform_metadata": metadata or {},
        }
