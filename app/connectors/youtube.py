import re
from typing import Any

from app.config import settings
from app.connectors.apify import run_apify_actor, to_int
from app.connectors.base import BaseConnector


def _youtube_input(entity: str, actor: str, max_results: int = 25) -> dict[str, Any]:
    cleaned = entity.strip()
    if actor.strip().endswith("youtube-channel-scraper"):
        if cleaned.startswith(("http://", "https://")):
            channel_url = cleaned
        else:
            handle = re.sub(r"[^A-Za-z0-9_.-]+", "", cleaned.lstrip("@"))
            channel_url = f"https://www.youtube.com/@{handle}" if handle else cleaned
        return {
            "startUrls": [{"url": channel_url}],
            "maxResults": max_results,
            "maxResultsShorts": 0,
            "maxResultStreams": 0,
        }
    return {
        "searchQueries": [cleaned],
        "maxResults": max_results,
    }


class YouTubeConnector(BaseConnector):
    name = "youtube"

    def search(self, entity: str, interpretation: dict[str, Any]) -> dict[str, Any]:
        if not settings.apify_api_token:
            return {"items": [], "status": "not_configured", "reason": "Set APIFY_API_TOKEN"}

        actor = settings.apify_youtube_actor
        rows, error = run_apify_actor(actor, _youtube_input(entity, actor), limit=25)
        if error:
            return {"items": [], "status": "error", "reason": error}

        items = []
        for row in rows:
            title = (row.get("title") or "").strip()
            description = (row.get("text") or row.get("description") or "").strip()
            content = "\n".join(part for part in (title, description) if part).strip()
            if not content:
                continue
            video_url = row.get("url") or (
                f"https://www.youtube.com/watch?v={row['id']}" if row.get("id") else ""
            )
            items.append(self.normalize(
                entity=entity,
                author=row.get("channelName") or row.get("channelTitle") or row.get("author"),
                content=content,
                url=video_url,
                published_at=row.get("date") or row.get("publishedAt"),
                likes=to_int(row.get("likes")),
                comments=to_int(row.get("commentsCount") or row.get("numberOfComments")),
                source_type="video",
                metadata={
                    "provider": "Apify",
                    "actor": actor,
                    "video_id": row.get("id"),
                    "channel_url": row.get("channelUrl"),
                    "view_count": to_int(row.get("viewCount")),
                },
            ))
        return {"items": items, "status": "connected", "reason": None}
