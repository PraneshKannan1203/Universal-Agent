from typing import Any

from app.config import settings
from app.connectors.base import BaseConnector


class RedditConnector(BaseConnector):
    name = "reddit"

    def search(self, entity: str, interpretation: dict[str, Any]) -> dict[str, Any]:
        if not (settings.reddit_client_id and settings.reddit_client_secret):
            return {"items": [], "status": "not_configured", "reason": "Set REDDIT_CLIENT_ID and REDDIT_CLIENT_SECRET"}
        try:
            import praw

            reddit = praw.Reddit(
                client_id=settings.reddit_client_id,
                client_secret=settings.reddit_client_secret,
                user_agent=settings.reddit_user_agent,
            )
            reddit.read_only = True
            items = []
            for submission in reddit.subreddit("all").search(entity, limit=50):
                content = f"{submission.title}\n{submission.selftext}".strip()
                if not content:
                    continue
                items.append(self.normalize(
                    entity=entity,
                    author=str(submission.author) if submission.author else None,
                    content=content,
                    url=f"https://reddit.com{submission.permalink}",
                    published_at=submission.created_utc and __import__("datetime").datetime.fromtimestamp(
                        submission.created_utc, tz=__import__("datetime").timezone.utc
                    ).isoformat(),
                    likes=int(submission.score),
                    comments=int(submission.num_comments),
                    source_type="reddit_post",
                    metadata={"subreddit": submission.subreddit.display_name, "id": submission.id},
                ))
            return {"items": items, "status": "connected", "reason": None}
        except Exception as exc:
            return {"items": [], "status": "error", "reason": f"Reddit collection failed: {type(exc).__name__}"}
