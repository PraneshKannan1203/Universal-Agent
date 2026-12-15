from typing import Any

import httpx

from app.config import settings
from app.connectors.base import BaseConnector


class WebConnector(BaseConnector):
    name = "web"

    def search(self, entity: str, interpretation: dict[str, Any]) -> dict[str, Any]:
        items = []
        errors = []

        if settings.google_api_key and settings.google_cse_id:
            try:
                response = httpx.get("https://www.googleapis.com/customsearch/v1", params={
                    "key": settings.google_api_key,
                    "cx": settings.google_cse_id,
                    "q": entity,
                    "num": 10,
                }, timeout=20)
                response.raise_for_status()
                for result in response.json().get("items", []):
                    items.append(self.normalize(
                        entity=entity,
                        author=result.get("displayLink"),
                        content=f"{result.get('title', '')}\n{result.get('snippet', '')}".strip(),
                        url=result.get("link", ""),
                        published_at=None,
                        source_type="web",
                        metadata={"provider": "Google Custom Search"},
                    ))
            except Exception as exc:
                errors.append(f"Google CSE failed: {type(exc).__name__}")

        if settings.newsapi_key:
            try:
                response = httpx.get("https://newsapi.org/v2/everything", params={
                    "apiKey": settings.newsapi_key,
                    "q": entity,
                    "pageSize": 50,
                    "sortBy": "relevancy",
                }, timeout=20)
                response.raise_for_status()
                for article in response.json().get("articles", []):
                    items.append(self.normalize(
                        entity=entity,
                        author=(article.get("source") or {}).get("name"),
                        content=f"{article.get('title', '')}\n{article.get('description', '')}".strip(),
                        url=article.get("url", ""),
                        published_at=article.get("publishedAt"),
                        source_type="news",
                        metadata={"provider": "NewsAPI"},
                    ))
            except Exception as exc:
                errors.append(f"NewsAPI failed: {type(exc).__name__}")

        if items or (settings.google_api_key and settings.google_cse_id) or settings.newsapi_key:
            status = "connected" if not errors or items else "error"
            reason = "; ".join(errors) if errors else None
        elif errors:
            status = "error"
            reason = "; ".join(errors)
        else:
            status = "not_configured"
            reason = "Configure Google Custom Search or NewsAPI for general web search."
        return {"items": items, "status": status, "reason": reason}
