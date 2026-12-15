from typing import Any

from app.config import settings
from app.connectors.base import BaseConnector


class XConnector(BaseConnector):
    name = "x"

    def search(self, entity: str, interpretation: dict[str, Any]) -> dict[str, Any]:
        if not settings.x_bearer_token:
            return {"items": [], "status": "not_configured", "reason": "Set X_BEARER_TOKEN"}
        try:
            import tweepy

            client = tweepy.Client(bearer_token=settings.x_bearer_token)
            response = client.search_recent_tweets(
                query=f'"{entity}" -is:retweet',
                max_results=100,
                tweet_fields=["created_at", "public_metrics", "author_id"],
            )
            items = []
            for tweet in response.data or []:
                metrics = tweet.public_metrics or {}
                items.append(self.normalize(
                    entity=entity,
                    author=str(tweet.author_id) if tweet.author_id else None,
                    content=tweet.text,
                    url=f"https://x.com/i/web/status/{tweet.id}",
                    published_at=tweet.created_at.isoformat() if tweet.created_at else None,
                    likes=metrics.get("like_count"),
                    comments=metrics.get("reply_count"),
                    shares=metrics.get("retweet_count"),
                    source_type="social_post",
                    metadata={"tweet_id": str(tweet.id)},
                ))
            return {"items": items, "status": "connected", "reason": None}
        except Exception as exc:
            return {"items": [], "status": "error", "reason": f"X collection failed: {type(exc).__name__}"}
