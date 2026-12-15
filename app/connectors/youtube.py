from typing import Any

from app.config import settings
from app.connectors.base import BaseConnector


class YouTubeConnector(BaseConnector):
    name = "youtube"

    def search(self, entity: str, interpretation: dict[str, Any]) -> dict[str, Any]:
        if not settings.youtube_api_key:
            return {"items": [], "status": "not_configured", "reason": "Set YOUTUBE_API_KEY"}
        try:
            from googleapiclient.discovery import build

            youtube = build("youtube", "v3", developerKey=settings.youtube_api_key)
            response = youtube.search().list(
                q=entity, part="snippet", type="video", maxResults=50, relevanceLanguage="en"
            ).execute()
            items = []
            for video in response.get("items", []):
                snippet = video.get("snippet", {})
                video_id = video.get("id", {}).get("videoId")
                if not video_id:
                    continue
                items.append(self.normalize(
                    entity=entity,
                    author=snippet.get("channelTitle"),
                    content=f"{snippet.get('title', '')}\n{snippet.get('description', '')}".strip(),
                    url=f"https://www.youtube.com/watch?v={video_id}",
                    published_at=snippet.get("publishedAt"),
                    source_type="video",
                    metadata={"video_id": video_id, "channel_id": snippet.get("channelId")},
                ))
            return {"items": items, "status": "connected", "reason": None}
        except Exception as exc:
            return {"items": [], "status": "error", "reason": f"YouTube collection failed: {type(exc).__name__}"}
