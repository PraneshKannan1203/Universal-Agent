# Known limitations

This file documents gaps in the current implementation so that users do not mistake a working prototype for full platform coverage or validated intelligence.

## Search interpretation

- Query parsing is deterministic regex/keyword logic; the configured OpenAI settings are not used.
- Entity type and ambiguous-name flags are heuristics.
- The service does not ask a follow-up question to resolve common-person identity.
- Parsed date, language, and geography are not consistently enforced by connectors.

## Collection

- Connector coverage depends on credentials, provider plans, endpoint access, and quotas.
- Reddit and X adapters return bounded recent/search results; not complete archives.
- Instagram reads authorized account media and matches captions; it is not platform-wide mention search.
- Bitscale returns LinkedIn people/engagement signals, not general post search or full post text; its API requires a paid plan and consumes credits.
- YouTube returns video metadata; comments/transcripts are not collected.
- Google News RSS and optional web/news providers may return only partial coverage.
- Pagination, standardized retries/backoff, and shared rate-limit handling are not implemented across connectors.
- The current source set does not include dedicated public blog/forum crawling.

## Analysis

- Sentiment uses fixed English word lists and is not context-aware or calibrated.
- Topics are frequent words, not semantic topic clusters.
- Relevance is token overlap, not semantic similarity.
- `verified` is a threshold label, not a truth or identity check.
- No dedicated emotion, complaint, or praise detector is implemented.
- No labeled precision/recall benchmark is shipped.
- Trends are within-search frequencies; historical snapshots are stored but not visualized as time series.

## Platform and infrastructure

- Search tasks run in-process with FastAPI background tasks.
- There is no authentication, authorization, user tenancy, or durable queue.
- Database schema creation uses `create_all`; no migration system is included.
- PostgreSQL needs a compatible DBAPI driver installed separately.
- CORS is permissive for development.

## Planned maturity path

Prioritize authorized connector quality, enforced filters, structured API errors, durable jobs, access controls, migrations, and a labeled evaluation corpus before presenting broad claims about coverage or accuracy.
