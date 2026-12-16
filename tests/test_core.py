from app.services.query import parse_query
from app.services.intelligence import deduplicate, relevance, sentiment, verify_and_enrich


def test_query_parser_extracts_filters():
    parsed = parse_query(
        "Find negative discussions about OpenAI on Reddit and X during the last 30 days.",
    )
    assert parsed["entity"] == "OpenAI"
    assert parsed["sentiment_filter"] == "negative"
    assert parsed["date_range"] == "last_30_days"
    assert "reddit" in parsed["platforms"]
    assert "x" in parsed["platforms"]


def test_query_parser_defaults():
    parsed = parse_query("What are people saying about TCS?")
    assert parsed["entity"] == "TCS"
    assert parsed["sentiment_filter"] == "all"
    assert parsed["language"] == "all"
    assert "bitscale" not in parsed["platforms"]
    assert "linkedin" not in parsed["platforms"]


def test_query_parser_selects_bitscale_only_when_linkedin_is_requested():
    parsed = parse_query("Find LinkedIn engagement about OpenAI")

    assert parsed["platforms"] == ["bitscale"]


def test_sentiment_and_relevance_are_deterministic():
    assert sentiment("This service is excellent and helpful")[0] == "positive"
    assert sentiment("The app has a slow bug and is broken")[0] == "negative"
    assert relevance("OpenAI", "OpenAI released a useful update") == 1.0


def test_sentiment_handles_simple_negation_without_crossing_sentences():
    assert sentiment("The service is not good")[0] == "negative"
    assert sentiment("The service is not bad")[0] == "positive"
    assert sentiment("Not good. Excellent update.")[0] == "neutral"
    assert sentiment("Not only good, but excellent")[0] == "positive"


def test_deduplication_removes_duplicate_urls():
    items = [
        {"url": "https://example.com/a", "content": "OpenAI is innovative"},
        {"url": "https://example.com/a", "content": "OpenAI is innovative"},
    ]
    assert len(deduplicate(items)) == 1


def test_verifier_filters_sentiment_when_requested():
    items = [{
        "platform": "web",
        "entity": "OpenAI",
        "author": None,
        "content": "OpenAI has an awful and slow bug",
        "url": "https://example.com/negative",
        "published_at": None,
        "collected_at": "2026-12-15T00:00:00Z",
        "likes": None,
        "comments": None,
        "shares": None,
        "source_type": "news",
        "platform_metadata": {},
    }]
    result = verify_and_enrich(items, "OpenAI", "negative")
    assert len(result) == 1
    assert result[0]["sentiment"] == "negative"
    assert result[0]["verification_status"] == "unverified"


def test_reaction_only_engagement_signals_are_not_sentiment_labeled():
    item = {
        "platform": "bitscale",
        "entity": "OpenAI",
        "author": "Jane Doe",
        "content": "LinkedIn engagement signal matching 'OpenAI'.",
        "url": "https://www.linkedin.com/posts/example-post",
        "published_at": None,
        "collected_at": "2026-12-15T00:00:00Z",
        "likes": None,
        "comments": None,
        "shares": None,
        "source_type": "engagement_signal",
        "platform_metadata": {
            "keyword": "OpenAI",
            "comment_text_available": False,
            "source_id": "engagement-1",
        },
    }

    second_item = {
        **item,
        "platform_metadata": {**item["platform_metadata"], "source_id": "engagement-2"},
    }
    all_results = verify_and_enrich([item.copy(), second_item], "OpenAI")
    negative_results = verify_and_enrich([item.copy()], "OpenAI", "negative")

    assert len(all_results) == 2
    assert all_results[0]["sentiment"] == "neutral"
    assert all_results[0]["sentiment_confidence"] is None
    assert all_results[0]["topics"] == []
    assert negative_results == []
