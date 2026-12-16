# API reference

The FastAPI application publishes interactive OpenAPI documentation at `/docs` and a JSON schema at `/openapi.json`.

Base URL in local development: `http://127.0.0.1:8000`.

## Public access

The dashboard and API are open to everyone and do not require sign-in or an access key. Search and chat limits return 429 with a `Retry-After` header when exceeded; the limits are per-process.

## `POST /api/search`

Create a search. The request body is validated by `SearchRequest`.

```json
{
  "query": "Find negative discussions about OpenAI on Reddit",
  "platforms": ["reddit"],
  "date_range": "all",
  "language": "all",
  "sentiment": "all"
}
```

`query` must contain 2–2000 non-whitespace characters. Supported platforms are `reddit`, `x`, `instagram`, `bitscale`, `youtube`, `google`, and `web`. `bitscale` searches LinkedIn engagement signals and requires a paid Bitscale API plan and credits; it is not full LinkedIn post search. It is not included in the default platform list, so it only runs when explicitly selected or named in the query. `platforms` may be an empty array; an empty selection allows the query parser to infer platforms or defaults to its configured platform list. Sentiment is one of `all`, `positive`, `negative`, or `neutral`. Date range accepts `all`, `today`, or `last_N_day(s)`, `last_N_week(s)`, and `last_N_month(s)` with N from 1 to 3650. Language accepts `all` or a language tag such as `en` or `en-US`. The accepted response contains `search_id`, initial `status`, and the parsed `interpretation`. The search runs after the response is returned.

## `POST /api/bulk-search`

Upload a `.csv`, `.txt`, or `.xlsx` file containing one query per row (CSV/XLSX) or line (TXT). CSV/XLSX files may use a `query`, `search`, `entity`, or `topic` column; otherwise the first column is used. Blank and duplicate queries are skipped. Uploads are limited to 2 MB and 25 unique queries. Optional multipart fields are `platforms` (a JSON array), `date_range`, `language`, and `sentiment`. Each query creates its own ordinary search session, processed sequentially in the background. The response includes a `batch_id`; poll `GET /api/bulk-search/{batch_id}` for each query's status and mention count.

`GET /api/bulk-search/{batch_id}/csv` downloads a combined CSV with the query associated with each collected record. Individual search CSV downloads are available through the normal report endpoint. Bulk searches use the normal per-process search rate limit and can consume provider quotas for every query.

## `GET /api/search/{search_id}`

Returns the original query, interpretation, status, progress percentage, error (if failed), and start/completion timestamps. Returns 404 if the search ID does not exist.

Status values currently used are `queued`, `running`, `completed`, and `failed`.

## `GET /api/results/{search_id}`

Returns normalized `items`, the aggregate `report`, and `platform_status`. If the search exists but is still running, results may be incomplete and the report may be an empty aggregate.

## `GET /api/reports/{search_id}`

Returns the saved aggregate report, connector status map, and creation time. Returns 404 with `Report not ready` if aggregation has not completed.

## `GET /api/reports/{search_id}/json`

Returns a JSON export with `search_id` and the aggregate `report`.

## `GET /api/reports/{search_id}/csv`

Downloads collected rows as CSV. Columns include source platform, entity, author, content, URL, publication and collection timestamps, available engagement values, sentiment, relevance, source type, and verification status.

## `GET /api/reports/{search_id}/pdf`

Downloads a compact PDF summary with total mentions and up to 12 of the most relevant items. Requires the `reportlab` dependency.

## `GET /api/platforms`

Returns connector names and a coarse configuration state. This is a credential-presence check, not a live connectivity probe or a promise of API access.

## `GET /api/health`

Checks database connectivity and returns service status and a timestamp without revealing the database connection URL. It is not an upstream-provider readiness check.

## `GET /api/chat/status`

Returns whether `OPENAI_API_KEY` is configured and the selected model name. The API key itself is never returned.

## `POST /api/chat`

Creates one general-assistant reply for a client-managed conversation. Request history contains only `user` and `assistant` messages; the server adds its own system prompt.

```json
{
  "messages": [
    {"role": "user", "content": "Explain precision and recall simply."}
  ]
}
```

The request accepts 1–20 messages, up to 4,000 characters per message and 20,000 characters total. The final message must be from the user. The response includes `reply` and `model`. Returns 503 until an OpenAI API key is configured; provider errors return 502.

## Error behavior

Validation errors use FastAPI's standard 422 response. Missing search/report resources return 404. Connector failures are represented per platform in `platform_status`; a failed individual platform does not inherently prevent other connectors from running. Search/chat limits return 429 with a `Retry-After` header when exceeded.
