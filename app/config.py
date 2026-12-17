from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str = "sqlite:///./universal_agent.db"
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"
    search_requests_per_minute: int = Field(default=10, ge=1, le=600)
    chat_requests_per_minute: int = Field(default=20, ge=1, le=600)
    openai_api_key: str = ""
    openai_model: str = "gpt-4o-mini"
    reddit_client_id: str = ""
    reddit_client_secret: str = ""
    reddit_user_agent: str = "UniversalSocialIntelligenceAgent/1.0"
    x_bearer_token: str = ""
    instagram_access_token: str = ""
    instagram_user_id: str = ""
    bitscale_api_key: str = ""
    youtube_api_key: str = ""
    google_api_key: str = ""
    google_cse_id: str = ""
    newsapi_key: str = ""
    serpapi_key: str = ""
    supabase_url: str = ""
    supabase_key: str = ""
    supabase_contacts_table: str = "contacts"
    apify_api_token: str = ""
    apify_youtube_actor: str = "streamers/youtube-channel-scraper"
    apify_instagram_actor: str = "apify/instagram-scraper"
    apify_x_actor: str = "apidojo/tweet-scraper"


settings = Settings()
