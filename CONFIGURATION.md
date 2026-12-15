# Configuration reference

Settings are loaded by Pydantic Settings from environment variables and, when present, `.env` in the current working directory. Environment values take precedence. Unrecognized values are ignored by the current settings model.

| Variable | Default | Purpose |
| --- | --- | --- |
| `DATABASE_URL` | `sqlite:///./universal_agent.db` | SQLAlchemy database connection URL. |
| `OPENAI_API_KEY` | empty | Enables the in-app general chat endpoint. Keep this secret on the backend. |
| `OPENAI_MODEL` | `gpt-4o-mini` | Chat completion model name. Query parsing and sentiment analysis do not call this model. |
| `REDDIT_CLIENT_ID` | empty | Reddit API client ID. |
| `REDDIT_CLIENT_SECRET` | empty | Reddit API client secret. |
| `REDDIT_USER_AGENT` | `UniversalSocialIntelligenceAgent/1.0` | Reddit client identification string. |
| `X_BEARER_TOKEN` | empty | X API bearer token. |
| `INSTAGRAM_ACCESS_TOKEN` | empty | Meta Graph API access token. |
| `INSTAGRAM_USER_ID` | empty | Authorized Instagram account ID used by the adapter. |
| `LINKEDIN_ACCESS_TOKEN` | empty | Token-presence setting; does not by itself enable search. |
| `YOUTUBE_API_KEY` | empty | YouTube Data API key. |
| `GOOGLE_API_KEY` | empty | Google Custom Search API key. |
| `GOOGLE_CSE_ID` | empty | Google Programmable Search Engine ID. |
| `NEWSAPI_KEY` | empty | NewsAPI key. |
| `SERPAPI_KEY` | empty | Reserved setting; no current adapter reads it. |

## Local setup

```powershell
copy .env.example .env
```

Edit `.env` locally. It is excluded from Git. Do not paste credentials into issue reports, logs, screenshots, or commits.

To enable in-app AI chat, add your own OpenAI API key to the local `.env`, restart the backend, then confirm `GET /api/chat/status` returns `"configured": true`. The browser never receives the key. Chat requests are sent to the configured provider and may incur provider charges.

## PostgreSQL

Set `DATABASE_URL` to a SQLAlchemy PostgreSQL URL and install a compatible PostgreSQL DBAPI driver in the environment. The repository currently ships with SQLite as its default and does not pin a PostgreSQL driver.

## Configuration checks

`GET /api/platforms` checks whether required environment values are non-empty. It does not validate tokens against providers. A `configured` result therefore does not guarantee that the credentials are valid, authorized for a particular endpoint, or within quota.
