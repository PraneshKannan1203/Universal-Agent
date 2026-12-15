# API reference

The FastAPI application publishes interactive OpenAPI documentation at `/docs` and a JSON schema at `/openapi.json`.

Base URL in local development: `http://127.0.0.1:8000`.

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

`query` must contain 2–2000 characters. `platforms` may be an empty array; an empty selection allows the query parser to infer platforms or defaults to its configured platform list. The accepted response contains `search_id`, initial `status`, and the parsed `interpretation`. The search runs after the response is returned.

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

Returns service status, configured database URL, and a timestamp. It is not a full database or upstream-provider readiness check.

## Error behavior

Validation errors use FastAPI's standard 422 response. Missing search/report resources return 404. Connector failures are represented per platform in `platform_status`; a failed individual platform does not inherently prevent other connectors from running.
