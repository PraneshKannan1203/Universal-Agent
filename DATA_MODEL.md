# Data model

The SQLAlchemy models are defined in `app/models.py`. Tables are created from model metadata when the FastAPI application module loads. The project does not currently include schema migration tooling.

## Tables

### `search_queries`

Stores the original user query, its normalized interpretation as JSON text, and creation time.

### `search_sessions`

Tracks a query's asynchronous execution: query ID, lifecycle status, progress, failure text, and start/completion timestamps. `query_id` is indexed but is not declared as a database foreign-key constraint.

### `collected_content`

Stores normalized evidence. Key fields include platform, entity, author, content, original URL, publication time, collection time, optional engagement counts, sentiment label/confidence, topic list JSON, relevance score, source type, verification status, and platform-specific metadata JSON.

Publication time is currently stored as a string to accommodate provider formats. Collection time is an ISO timestamp string.

### `platform_metadata`

Stores one collection status record per platform execution, including a reason when the source is unconfigured or failed.

### `reports`

Stores the aggregate report and platform status map as JSON text for a completed search.

### `historical_snapshots`

Stores a point-in-time aggregate containing entity, total mentions, sentiment counts, topics, and capture time. The current dashboard does not yet query these snapshots to chart historical change.

## Relationships and ownership

Search queries are associated with sessions using `SearchSession.query_id`. Collected content, reports, platform metadata, and historical snapshots refer to a session by `search_id`. These identifiers are indexed where lookup is expected, but the schema currently relies on application-level consistency rather than declared foreign-key relationships.

## Database options

SQLite is the local default. To use PostgreSQL, supply a PostgreSQL SQLAlchemy URL and install an appropriate driver. Use a migration system before evolving production schemas; `create_all()` creates missing tables but does not migrate existing ones.

The local database is intentionally ignored by Git and should not be committed.
