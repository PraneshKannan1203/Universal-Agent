# Connector setup and source coverage

Every connector implements `search(entity, interpretation)` and returns a structured result containing `items`, `status`, and `reason`. Normalized items preserve source URLs and collection timestamps. A connector without credentials or an accessible public source must report `not_configured`; it must not invent results.

## Current adapters

| Adapter | Credential | Current behavior |
| --- | --- | --- |
| Reddit | `REDDIT_CLIENT_ID`, `REDDIT_CLIENT_SECRET` | Uses read-only PRAW search across `all`, with a bounded result count. Searches submissions, not comments. See [Reddit API setup](REDDIT_API_README.md). |
| X | `X_BEARER_TOKEN` | Uses the official API client recent-search endpoint; access, usage charges, and result windows depend on the X API plan. Do not assume a free search tier. |
| Instagram | `INSTAGRAM_ACCESS_TOKEN`, `INSTAGRAM_USER_ID` | Reads authorized account media through the Meta Graph API and filters captions for the entity. It is not global public-mention search. |
| Bitscale (LinkedIn engagement) | `BITSCALE_API_KEY` | Searches recent LinkedIn posts by keyword and returns people who authored or engaged with them. Requires a paid Bitscale plan and consumes credits per returned row; it does not return general post text. |
| YouTube | `YOUTUBE_API_KEY` | Uses YouTube Data API video search; current results are video metadata, not transcript/comment search. |
| Google News | No key | Searches the public Google News RSS feed, with a bounded result count. The feed can change or be unavailable and does not represent all news coverage. |
| Web | `GOOGLE_API_KEY` + `GOOGLE_CSE_ID` or `NEWSAPI_KEY` | Uses configured Google Custom Search and/or NewsAPI sources for general web results. |

Google News is a separate connector from general web search. Its public RSS feed requires no Google API key; the optional Google Custom Search credentials apply only to the `web` adapter.
The Bitscale integration is a separate engagement-signal source, not a replacement for full LinkedIn post collection. It is not included in the default source list; select it explicitly to avoid unexpected credit usage. Searches are limited to the last 30 days and request at most 25 rows to limit credit usage. Comments with returned text can be analyzed; reaction-only rows are labeled neutral and omitted when a sentiment filter is selected.

## Credentials and authorization

Use credentials issued by the platform or an approved provider for an account and use case you are authorized to access. Never put tokens in source files or commit `.env`. Keep API quotas, retention terms, and provider policies in view.

Copy `.env.example` to `.env` for local development and fill only the variables for integrations you are authorized to use. Restart the backend after changing environment settings.

## Troubleshooting a connector

1. Check `/api/platforms` for missing credential configuration.
2. Run a small search selecting only the connector under investigation.
3. Inspect `platform_status` in `/api/results/{search_id}`.
4. Confirm the provider account has the required API access and quota.
5. Review the adapter's error reason and provider-side status.

The application does not bypass login, access controls, CAPTCHA, paywalls, or provider restrictions. Do not treat the number of returned results as total platform coverage.
