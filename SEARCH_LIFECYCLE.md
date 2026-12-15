# Search lifecycle

## 1. Accept and interpret

`POST /api/search` validates a `SearchRequest`, then calls the deterministic parser. Explicit non-empty filters are merged into the interpretation. The original query and interpretation are stored as a `SearchQuery`.

## 2. Create a session

A `SearchSession` is created with `queued` status and zero progress. The API schedules `run_search` as a FastAPI background task and returns a search ID. This is not a separate worker process or durable queue.

## 3. Collect from selected sources

The worker marks the session `running`, then invokes each selected connector sequentially. The connector returns normalized items and a status/reason. Platform status is persisted even when the connector yields no items. Progress advances as connector calls complete.

If `google` is selected, the worker also routes collection through the `web` connector. Connector selection is not evidence that the external source is available; inspect returned status.

## 4. Enrich and deduplicate

The intelligence service calculates entity-token overlap, assigns a lexicon-based sentiment, extracts common words as topics, labels low-overlap items uncertain, applies the requested sentiment filter, and removes duplicate URLs or identical normalized content.

These are heuristics, not human verification or an LLM review.

## 5. Persist results and report

The worker saves the normalized items, aggregate report, connector status map, and a historical snapshot. On success it marks the session `completed` and progress 100. On an exception it marks the session `failed` and stores error text.

## 6. Read and export

Clients poll `GET /api/search/{search_id}` for status, then fetch `/api/results/{search_id}` or `/api/reports/{search_id}`. Completed report data can be downloaded as JSON, CSV, or PDF.

## Empty and partial outcomes

A completed search may contain no items if sources are unconfigured, restricted, unavailable, or returned no matching records. A platform error is not equivalent to a successful empty search. Always report platform statuses alongside conclusions.

## Operational limits

Searches run sequentially within the API process. There is no durable queue, cancellation endpoint, retry scheduler, or recovery mechanism for a process crash. Long-running production deployments should move this work to a durable background worker.
