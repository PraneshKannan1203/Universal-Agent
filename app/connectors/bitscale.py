import hashlib
import json
import re
import time
from typing import Any
from urllib.parse import quote

import httpx

from app.config import settings
from app.connectors.base import BaseConnector


API_URL = "https://api.bitscale.ai/api/v1"
MAX_RESULTS = 25
POLL_INTERVAL_SECONDS = 3
MAX_POLL_SECONDS = 600


class BitScaleConnector(BaseConnector):
    name = "bitscale"

    def search(self, entity: str, interpretation: dict[str, Any]) -> dict[str, Any]:
        if not settings.bitscale_api_key:
            return {
                "items": [],
                "status": "not_configured",
                "reason": "Set BITSCALE_API_KEY; the Bitscale Sources API requires a paid plan",
            }

        headers = {
            "X-API-KEY": settings.bitscale_api_key,
            "Content-Type": "application/json",
        }
        try:
            response = httpx.post(
                f"{API_URL}/sources/linkedinPeopleFromKeywords/search",
                headers=headers,
                json={
                    "filters": {
                        "postKeywords": [entity],
                        "timeFrame": self._time_frame(interpretation.get("date_range", "all")),
                    },
                    "limit": MAX_RESULTS,
                },
                timeout=60,
            )
            payload, error = self._decode_response(response)
            if error:
                return self._error(error)

            if response.status_code == 202 or payload.get("status") == "running":
                run_id = payload.get("run_id")
                if not isinstance(run_id, str) or not run_id:
                    return self._error("Bitscale returned a running search without a run ID.")
                payload, error = self._poll_run(run_id, headers)
                if error:
                    return self._error(error)

            if payload.get("status") == "failed":
                return self._error("Bitscale reported that the LinkedIn search failed.")

            result = payload.get("result")
            rows = result.get("rows") if isinstance(result, dict) else None
            if not isinstance(rows, list):
                return self._error("Bitscale returned an unexpected search result.")

            return {
                "items": self._normalize_rows(entity, rows),
                "status": "connected",
                "reason": None,
            }
        except httpx.HTTPError as exc:
            return self._error(f"Bitscale request failed ({type(exc).__name__}).")

    @staticmethod
    def _time_frame(date_range: str) -> str:
        if date_range == "today":
            return "24h"
        match = re.fullmatch(r"last_(\d+)_(day|days|week|weeks|month|months)", date_range)
        if not match:
            return "30d"
        amount = int(match.group(1))
        unit = match.group(2).rstrip("s")
        days = amount * {"day": 1, "week": 7, "month": 30}[unit]
        if days <= 1:
            return "24h"
        if days <= 7:
            return "7d"
        return "30d"

    @staticmethod
    def _decode_response(response: httpx.Response) -> tuple[dict[str, Any], str | None]:
        if response.status_code not in {200, 202}:
            reasons = {
                401: "Bitscale rejected BITSCALE_API_KEY.",
                402: "Bitscale has insufficient credits for this search.",
                403: "Bitscale API access requires a paid plan.",
                429: "Bitscale rate limit reached; try again later.",
            }
            return {}, reasons.get(response.status_code, f"Bitscale returned HTTP {response.status_code}.")
        try:
            payload = response.json()
        except ValueError:
            return {}, "Bitscale returned invalid JSON."
        if not isinstance(payload, dict):
            return {}, "Bitscale returned an unexpected response."
        return payload, None

    def _poll_run(
        self,
        run_id: str,
        headers: dict[str, str],
    ) -> tuple[dict[str, Any], str | None]:
        deadline = time.monotonic() + MAX_POLL_SECONDS
        url = f"{API_URL}/sources/runs/{quote(run_id, safe='')}"
        while time.monotonic() < deadline:
            response = httpx.get(url, headers=headers, timeout=60)
            if response.status_code == 202:
                time.sleep(POLL_INTERVAL_SECONDS)
                continue
            payload, error = self._decode_response(response)
            if error:
                return {}, error
            if payload.get("status") != "running":
                return payload, None
            time.sleep(POLL_INTERVAL_SECONDS)
        return {}, "Bitscale search timed out while waiting for results."

    def _normalize_rows(self, entity: str, rows: list[Any]) -> list[dict[str, Any]]:
        items = []
        for row in rows:
            if not isinstance(row, dict):
                continue
            post_url = row.get("postUrl") or row.get("permalink") or ""
            profile_url = row.get("profile") or ""
            url = post_url or profile_url
            if not isinstance(url, str) or not url:
                continue

            keyword = row.get("keyword") or entity
            comment_text = row.get("text")
            has_comment_text = isinstance(comment_text, str) and bool(comment_text.strip())
            content = comment_text.strip() if has_comment_text else (
                f"LinkedIn engagement signal matching '{keyword}'."
            )
            author = row.get("name")
            if not isinstance(author, str) or not author:
                person = row.get("reactor") or row.get("commenter")
                if isinstance(person, dict):
                    author = " ".join(
                        part for part in (person.get("firstName"), person.get("lastName")) if part
                    ) or None

            identity = {
                "profile": profile_url,
                "post_url": post_url,
                "type": row.get("type"),
                "reaction_type": row.get("reactionType"),
                "text": comment_text,
            }
            source_id = row.get("id") or hashlib.sha256(
                json.dumps(identity, sort_keys=True, default=str).encode("utf-8")
            ).hexdigest()

            items.append(self.normalize(
                entity=entity,
                author=author if isinstance(author, str) else None,
                content=content,
                url=url,
                published_at=None,
                source_type="engagement_signal",
                metadata={
                    "provider": "Bitscale",
                    "keyword": keyword,
                    "engagement_type": row.get("type"),
                    "reaction_type": row.get("reactionType"),
                    "profile_url": profile_url or None,
                    "post_url": post_url or None,
                    "comment_text_available": has_comment_text,
                    "source_id": str(source_id),
                },
            ))
        return items

    @staticmethod
    def _error(reason: str) -> dict[str, Any]:
        return {"items": [], "status": "error", "reason": reason}
