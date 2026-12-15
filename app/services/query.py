import re
from typing import Any

from app.config import settings


PLATFORMS = ("reddit", "x", "instagram", "linkedin", "youtube", "google", "web")


def parse_query(query: str, overrides: dict[str, Any] | None = None) -> dict[str, Any]:
    overrides = overrides or {}
    text = query.strip()

    platforms = []
    aliases = {
        "reddit": ("reddit",),
        "x": ("twitter", " x ", "x platform"),
        "instagram": ("instagram",),
        "linkedin": ("linkedin",),
        "youtube": ("youtube",),
        "google": ("google", "news"),
        "web": ("blog", "forum", "web", "website"),
    }
    lowered = f" {text.lower()} "
    for platform, terms in aliases.items():
        if any(term.strip() in lowered for term in terms):
            if platform not in platforms:
                platforms.append(platform)
    if not platforms:
        platforms = list(PLATFORMS)

    sentiment = "all"
    for value in ("negative", "positive", "neutral"):
        if re.search(rf"\b{value}\b", text, re.I):
            sentiment = value
            break

    date_range = "all"
    last_match = re.search(r"last\s+(\d+)\s+(day|days|week|weeks|month|months)", text, re.I)
    if last_match:
        amount = int(last_match.group(1))
        unit = last_match.group(2).lower().rstrip("s")
        date_range = f"last_{amount}_{unit}{'' if amount == 1 else 's'}"
    elif re.search(r"\btoday\b", text, re.I):
        date_range = "today"

    entity = text
    about_match = re.search(r"(?:about|for|saying about)\s+(.+?)(?:\s+(?:on|during|in|from|with)\s+|[.?]|$)", text, re.I)
    negative_match = re.search(r"(?:negative|positive|neutral)\s+(?:discussions?|mentions?|feedback)\s+(?:about|for)\s+(.+?)(?:\s+(?:on|during|in|with)\s+|[.?]|$)", text, re.I)
    find_match = re.search(r"(?:find|search|analyze)\s+(?:discussions?\s+)?(?:about|for)?\s*(.+?)(?:\s+(?:on|during|in)\s+|[.?]|$)", text, re.I)
    for match in (negative_match, about_match, find_match):
        if match:
            candidate = match.group(1).strip(" \"'")
            if candidate:
                entity = candidate
                break

    stop_words = {"people", "users", "saying", "discussions", "discussion", "about", "find", "search", "what", "are"}
    entity_type = "topic"
    lower_entity = entity.lower()
    if any(word in lower_entity for word in ("company", "openai", "tcs", "inc", "corp", "llc", "brand", "startup")):
        entity_type = "company"
    elif re.search(r"\b(public figure|elon musk|actor|politician|ceo)\b", lower_entity, re.I):
        entity_type = "person"
    elif re.search(r"\b(iphone|product|software|python)\b", lower_entity, re.I):
        entity_type = "product"

    words = [word for word in re.findall(r"[A-Za-z][A-Za-z0-9_-]{2,}", entity) if word.lower() not in stop_words]
    keywords = list(dict.fromkeys([entity] + words))

    result = {
        "entity": entity,
        "entity_type": entity_type,
        "search_intent": "negative_opinion" if sentiment == "negative" else "public_opinion",
        "platforms": platforms,
        "sentiment_filter": sentiment,
        "date_range": date_range,
        "language": "all",
        "geographic_filters": [],
        "keywords": keywords,
        "related_search_terms": keywords[:8],
        "ambiguous": bool(re.match(r"^[A-Za-z]+\s+[A-Za-z]+$", entity) and entity_type == "person"),
    }
    result.update({key: value for key, value in overrides.items() if value not in (None, "", [])})
    return result
