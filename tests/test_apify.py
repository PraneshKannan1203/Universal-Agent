from app.config import settings
from app.connectors import instagram, x, youtube


def test_apify_connectors_not_configured(monkeypatch):
    monkeypatch.setattr(settings, "apify_api_token", "")
    for cls in (youtube.YouTubeConnector, instagram.InstagramConnector, x.XConnector):
        res = cls().search("Stripe", {})
        assert res["status"] == "not_configured"
        assert res["items"] == []


def test_apify_connectors_normalize_rows(monkeypatch):
    monkeypatch.setattr(settings, "apify_api_token", "apify-test")

    monkeypatch.setattr(
        youtube,
        "run_apify_actor",
        lambda actor, run_input, limit=25: (
            [{"title": "Stripe Tour", "text": "Overview", "url": "https://youtube.com/watch?v=1", "channelName": "Stripe", "likes": "10"}],
            None,
        ),
    )
    yt = youtube.YouTubeConnector().search("Stripe", {})
    assert yt["status"] == "connected"
    assert len(yt["items"]) == 1
    assert yt["items"][0]["likes"] == 10

    monkeypatch.setattr(
        instagram,
        "run_apify_actor",
        lambda actor, run_input, limit=25: (
            [{"caption": "Stripe launch", "ownerUsername": "stripe", "shortCode": "abc", "likesCount": 5, "commentsCount": 2}],
            None,
        ),
    )
    ig = instagram.InstagramConnector().search("Stripe", {})
    assert ig["status"] == "connected"
    assert ig["items"][0]["url"] == "https://www.instagram.com/p/abc/"

    monkeypatch.setattr(
        x,
        "run_apify_actor",
        lambda actor, run_input, limit=25: (
            [{"id": "99", "fullText": "Using Stripe", "author": {"userName": "dev"}, "likeCount": 3, "replyCount": 1, "retweetCount": 0}],
            None,
        ),
    )
    x_res = x.XConnector().search("Stripe", {})
    assert x_res["status"] == "connected"
    assert x_res["items"][0]["author"] == "dev"
