import re
from typing import Any

from app.config import settings
from app.connectors.apify import run_apify_actor, to_int
from app.connectors.base import BaseConnector


def _instagram_input(entity: str, max_results: int = 10) -> dict[str, Any]:
    cleaned = entity.strip()
    if cleaned.startswith(("http://", "https://")):
        return {
            "directUrls": [cleaned],
            "resultsType": "posts",
            "resultsLimit": max_results,
        }
    if cleaned.startswith("#"):
        return {
            "search": cleaned.lstrip("#"),
            "searchType": "hashtag",
            "resultsType": "posts",
            "resultsLimit": max_results,
        }
    return {
        "search": re.sub(r"\s+", "", cleaned.lstrip("@")),
        "searchType": "hashtag",
        "resultsType": "posts",
        "resultsLimit": max_results,
    }


class InstagramConnector(BaseConnector):
    name = "instagram"

    def search(self, entity: str, interpretation: dict[str, Any]) -> dict[str, Any]:
        if not settings.apify_api_token:
            return {"items": [], "status": "not_configured", "reason": "Set APIFY_API_TOKEN"}

        actor = settings.apify_instagram_actor
        rows, error = run_apify_actor(actor, _instagram_input(entity, max_results=10), limit=10)
        if error:
            return {"items": [], "status": "error", "reason": error}

        items = []
        for row in rows:
            caption = (row.get("caption") or row.get("alt") or "").strip()
            if not caption:
                continue
            items.append(self.normalize(
                entity=entity,
                author=row.get("ownerUsername") or row.get("ownerFullName"),
                content=caption,
                url=row.get("url") or (
                    f"https://www.instagram.com/p/{row['shortCode']}/" if row.get("shortCode") else ""
                ),
                published_at=row.get("timestamp"),
                likes=to_int(row.get("likesCount")),
                comments=to_int(row.get("commentsCount")),
                source_type="social_post",
                metadata={
                    "provider": "Apify",
                    "actor": actor,
                    "post_id": row.get("id"),
                    "short_code": row.get("shortCode"),
                    "media_type": row.get("type"),
                },
            ))
        return {"items": items, "status": "connected", "reason": None}
