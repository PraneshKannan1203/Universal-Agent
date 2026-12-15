import json
import re
from collections import Counter, defaultdict
from hashlib import sha256
from typing import Iterable


POSITIVE = {
    "excellent", "great", "good", "love", "amazing", "best", "happy", "fast", "helpful",
    "innovative", "recommend", "positive", "successful", "impressed", "appreciate",
}
NEGATIVE = {
    "bad", "poor", "worst", "hate", "awful", "slow", "broken", "bug", "issue", "problem",
    "complaint", "disappointed", "frustrating", "negative", "expensive", "failure", "scam",
}


def sentiment(content: str) -> tuple[str, float]:
    words = set(re.findall(r"[a-z]+", content.lower()))
    positive = len(words & POSITIVE)
    negative = len(words & NEGATIVE)
    if positive == negative:
        return "neutral", 0.55
    label = "positive" if positive > negative else "negative"
    confidence = min(0.95, 0.55 + (abs(positive - negative) * 0.12))
    return label, confidence


def topics(content: str, max_topics: int = 5) -> list[str]:
    words = re.findall(r"\b[A-Za-z][A-Za-z'-]{3,}\b", content.lower())
    stop = {"this", "that", "with", "from", "have", "about", "people", "what", "they", "their", "were", "been", "into"}
    counts = Counter(word for word in words if word not in stop)
    return [word for word, _ in counts.most_common(max_topics)]


def relevance(entity: str, content: str) -> float:
    entity_terms = {term for term in re.findall(r"[a-z0-9]+", entity.lower()) if len(term) > 1}
    content_terms = set(re.findall(r"[a-z0-9]+", content.lower()))
    if not entity_terms:
        return 0.0
    overlap = len(entity_terms & content_terms) / len(entity_terms)
    return round(min(1.0, overlap), 3)


def deduplicate(items: Iterable[dict]) -> list[dict]:
    unique = []
    seen_urls = set()
    seen_content = set()
    for item in items:
        url = item.get("url", "").strip()
        normalized_content = re.sub(r"\s+", " ", item.get("content", "").lower()).strip()
        content_hash = sha256(normalized_content.encode("utf-8")).hexdigest()
        if url and url in seen_urls:
            continue
        if normalized_content and content_hash in seen_content:
            continue
        if url:
            seen_urls.add(url)
        if normalized_content:
            seen_content.add(content_hash)
        unique.append(item)
    return unique


def verify_and_enrich(items: list[dict], entity: str, sentiment_filter: str = "all") -> list[dict]:
    verified = []
    for item in items:
        score = relevance(entity, item["content"])
        label, confidence = sentiment(item["content"])
        item_topics = topics(item["content"])
        item["relevance_score"] = score
        item["sentiment"] = label
        item["sentiment_confidence"] = confidence
        item["topics"] = item_topics
        item["verification_status"] = "verified" if score >= 0.25 else "uncertain"
        if sentiment_filter != "all" and item["sentiment"] != sentiment_filter:
            continue
        if item["content"].strip():
            verified.append(item)
    return deduplicate(verified)


def aggregate(items: list[dict]) -> dict:
    sentiments = Counter(item["sentiment"] for item in items)
    platforms = Counter(item["platform"] for item in items)
    topic_counts = Counter(topic for item in items for topic in item["topics"])
    platform_sentiment = defaultdict(Counter)
    for item in items:
        platform_sentiment[item["platform"]][item["sentiment"]] += 1

    positive = [item for item in items if item["sentiment"] == "positive"]
    negative = [item for item in items if item["sentiment"] == "negative"]
    ranked = sorted(items, key=lambda item: item["relevance_score"] or 0, reverse=True)
    total = len(items)
    return {
        "total_mentions": total,
        "sentiment_breakdown": {key: sentiments.get(key, 0) for key in ("positive", "negative", "neutral")},
        "platform_distribution": dict(platforms),
        "platform_comparison": {key: dict(value) for key, value in platform_sentiment.items()},
        "trending_topics": [{"topic": topic, "count": count} for topic, count in topic_counts.most_common(15)],
        "positive_feedback": positive[:10],
        "negative_feedback": negative[:10],
        "most_relevant": ranked[:20],
        "summary": build_summary(total, sentiments, topic_counts),
    }


def build_summary(total: int, sentiments: Counter, topics: Counter) -> str:
    if not total:
        return "No verified public evidence was collected. Data-source availability and credentials should be reviewed."
    dominant = sentiments.most_common(1)[0][0]
    top_topics = ", ".join(topic for topic, _ in topics.most_common(5)) or "none identified"
    return (
        f"Collected {total} verified or uncertain public items. "
        f"The most represented sentiment is {dominant}. "
        f"Frequently discussed subjects include {top_topics}. "
        "Sentiment is an AI-assisted estimate, not an objective judgment."
    )
