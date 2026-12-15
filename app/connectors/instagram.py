from typing import Any

import httpx

from app.config import settings
from app.connectors.base import BaseConnector


class InstagramConnector(BaseConnector):
    name = "instagram"

    def search(self, entity: str, interpretation: dict[str, Any]) -> dict[str, Any]:
        if not (settings.instagram_access_token and settings.instagram_user_id):
            return {"items": [], "status": "not_configured", "reason": "Set INSTAGRAM_ACCESS_TOKEN and INSTAGRAM_USER_ID"}
        try:
            url = f"https://graph.facebook.com/v21.0/{settings.instagram_user_id}/media"
            response = httpx.get(url, params={
                "access_token": settings.instagram_access_token,
                "fields": "id,caption,permalink,timestamp,like_count,comments_count,media_type",
                "limit": 100,
            }, timeout=20)
            response.raise_for_status()
            items = []
            for media in response.json().get("data", []):
                caption = media.get("caption", "")
                if entity.lower() not in caption.lower():
                    continue
                items.append(self.normalize(
                    entity=entity,
                    author=None,
                    content=caption,
                    url=media.get("permalink", ""),
                    published_at=media.get("timestamp"),
                    likes=media.get("like_count"),
                    comments=media.get("comments_count"),
                    source_type="social_post",
                    metadata={k: v for k, v in media.items() if k not in {"caption", "permalink"}},
                ))
            return {"items": items, "status": "connected", "reason": None}
        except Exception as exc:
            return {"items": [], "status": "error", "reason": f"Instagram collection failed: {type(exc).__name__}"}
