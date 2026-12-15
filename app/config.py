from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str = "sqlite:///./universal_agent.db"
    openai_api_key: str = ""
    openai_model: str = "gpt-4o-mini"
    reddit_client_id: str = ""
    reddit_client_secret: str = ""
    reddit_user_agent: str = "UniversalSocialIntelligenceAgent/1.0"
    x_bearer_token: str = ""
    instagram_access_token: str = ""
    instagram_user_id: str = ""
    linkedin_access_token: str = ""
    youtube_api_key: str = ""
    google_api_key: str = ""
    google_cse_id: str = ""
    newsapi_key: str = ""
    serpapi_key: str = ""


settings = Settings()
