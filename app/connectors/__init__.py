from app.connectors.reddit import RedditConnector
from app.connectors.x import XConnector
from app.connectors.instagram import InstagramConnector
from app.connectors.linkedin import LinkedinConnector
from app.connectors.youtube import YouTubeConnector
from app.connectors.google_news import GoogleNewsConnector
from app.connectors.web import WebConnector

CONNECTORS = (
    RedditConnector,
    XConnector,
    InstagramConnector,
    LinkedinConnector,
    YouTubeConnector,
    GoogleNewsConnector,
    WebConnector,
)
