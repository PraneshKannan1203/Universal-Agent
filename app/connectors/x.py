from typing import Any

from app.config import settings
from app.connectors.apify import run_apify_actor, to_int
from app.connectors.base import BaseConnector


class XConnector(BaseConnector):
    name = "x"

    def search(self, entity: str, interpretation: dict[str, Any]) -> dict[str, Any]:
        if not settings.apify_api_token:
            return {"items": [], "status": "not_configured", "reason": "Set APIFY_API_TOKEN"}

        actor = settings.apify_x_actor
        cleaned = entity.strip()
        run_input = (
            {"startUrls": [cleaned], "maxItems": 25}
            if cleaned.startswith(("http://", "https://"))
            else {"searchTerms": [cleaned], "sort": "Latest", "maxItems": 25}
        )
        rows, error = run_apify_actor(actor, run_input, limit=25)
        if error:
            return {"items": [], "status": "error", "reason": error}

        items = []
        for row in rows:
            text = (row.get("fullText") or row.get("text") or "").strip()
            if not text:
                continue
            author_obj = row.get("author") if isinstance(row.get("author"), dict) else {}
            author = (
                author_obj.get("userName")
                or author_obj.get("name")
                or row.get("authorUsername")
                or row.get("authorName")
            )
            tweet_id = row.get("id")
            url = row.get("url") or row.get("twitterUrl") or (
                f"https://x.com/i/web/status/{tweet_id}" if tweet_id else ""
            )
            items.append(self.normalize(
                entity=entity,
                author=author,
                content=text,
                url=url,
                published_at=row.get("createdAt"),
                likes=to_int(row.get("likeCount")),
                comments=to_int(row.get("replyCount")),
                shares=to_int(row.get("retweetCount")),
                source_type="social_post",
                metadata={
                    "provider": "Apify",
                    "actor": actor,
                    "tweet_id": str(tweet_id) if tweet_id is not None else None,
                },
            ))
        return {"items": items, "status": "connected", "reason": None}
