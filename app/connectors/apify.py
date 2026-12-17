import re
from typing import Any
from urllib.parse import quote

import httpx

from app.config import settings

APIFY_API_BASE = "https://api.apify.com/v2"


def to_int(value: Any) -> int | None:
    if isinstance(value, bool):
        return None
    if isinstance(value, int):
        return value
    if isinstance(value, float):
        return int(value)
    if isinstance(value, str):
        digits = re.sub(r"[^\d]", "", value)
        return int(digits) if digits else None
    return None


def run_apify_actor(
    actor: str,
    run_input: dict[str, Any],
    limit: int = 25,
    timeout: float = 120.0,
) -> tuple[list[dict[str, Any]], str | None]:
    """Run an Apify actor synchronously and return its dataset items."""
    if not settings.apify_api_token:
        return [], "Set APIFY_API_TOKEN"

    actor_id = quote(actor.strip().replace("/", "~"), safe="~")
    url = f"{APIFY_API_BASE}/acts/{actor_id}/run-sync-get-dataset-items"
    headers = {
        "Authorization": f"Bearer {settings.apify_api_token}",
        "Content-Type": "application/json",
    }
    try:
        response = httpx.post(
            url,
            headers=headers,
            params={"limit": limit},
            json=run_input,
            timeout=timeout,
        )
    except httpx.HTTPError as exc:
        return [], f"Apify request failed ({type(exc).__name__})."

    if response.status_code not in {200, 201}:
        reasons = {
            401: "Apify rejected APIFY_API_TOKEN.",
            402: "Apify account has insufficient credits or usage limit reached.",
            403: "Apify denied access to this actor.",
            404: f"Apify actor '{actor}' was not found.",
            429: "Apify rate limit reached; try again later.",
        }
        return [], reasons.get(response.status_code, f"Apify returned HTTP {response.status_code}.")

    try:
        payload = response.json()
    except ValueError:
        return [], "Apify returned invalid JSON."

    if not isinstance(payload, list):
        return [], "Apify returned an unexpected dataset response."

    return [row for row in payload if isinstance(row, dict)], None
