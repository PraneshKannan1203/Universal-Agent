from app.connectors.reddit import RedditConnector
from app.connectors.x import XConnector
from app.connectors.instagram import InstagramConnector
from app.connectors.bitscale import BitScaleConnector
from app.connectors.youtube import YouTubeConnector
from app.connectors.google_news import GoogleNewsConnector
from app.connectors.web import WebConnector

CONNECTORS = (
    RedditConnector,
    XConnector,
    InstagramConnector,
    BitScaleConnector,
    YouTubeConnector,
    GoogleNewsConnector,
    WebConnector,
)
