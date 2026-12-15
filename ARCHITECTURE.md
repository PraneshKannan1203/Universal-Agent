# Architecture

## System overview

Universal-Agent is a small, single-service research application. FastAPI exposes the HTTP API and serves a lightweight dashboard. SQLAlchemy stores searches, results, platform status, reports, and snapshots. Each platform adapter implements the same `BaseConnector` contract so collection sources can report data or an explicit unavailable/error state.

```text
Browser
  ├─ React + TypeScript source (frontend/)
  └─ FastAPI-served fallback UI (app/public/)
       └─ /api/search
            ├─ query parser
            ├─ authorized connectors
            ├─ verification and enrichment
            ├─ report aggregation
            └─ SQLAlchemy → SQLite by default
```

## Code areas

- `Universal_Agent.py` exports `app.main.app` as the ASGI entry point.
- `app/main.py` creates the FastAPI application, registers routes, and coordinates a search run.
- `app/schemas.py` validates HTTP request and response shapes.
- `app/config.py` loads settings from environment variables and `.env`.
- `app/database.py` creates the SQLAlchemy engine/session factory and dependency.
- `app/models.py` defines persistence tables and the collected-item serializer.
- `app/connectors/` contains independent data-source adapters.
- `app/services/query.py` parses query text and explicit request filters.
- `app/services/intelligence.py` scores relevance, assigns a lexicon-based sentiment, extracts frequent words, removes duplicates, and aggregates a report.
- `app/public/` contains the simple dashboard served from `/`.
- `frontend/` contains the richer React/TypeScript dashboard source and Vite development configuration.
- `tests/` contains focused unit and API tests.

## Search execution

`POST /api/search` persists the query and a queued `SearchSession`, then schedules `run_search` with FastAPI `BackgroundTasks`. The worker marks the session running, visits selected connectors, records platform states, enriches collected items, saves the report and a historical snapshot, and marks the session complete. The browser polls `GET /api/search/{search_id}` to follow progress.

This is an in-process background task, not a durable job queue. A process restart can interrupt an active search. For production workloads, use a durable worker and explicit retry policy.

## Frontend options

The React dashboard is developed with Vite and proxies `/api` to the backend during development. FastAPI also serves the plain JavaScript dashboard at `/` so the project can be used without starting the Vite server. Both use the same API.

## Persistence

SQLite is the default local database and writes `universal_agent.db` in the working directory. `.gitignore` excludes local database files and generated caches. PostgreSQL can be selected with a SQLAlchemy `DATABASE_URL` when a compatible DB driver is installed.

## Design boundaries

Connectors collect source evidence; analysis services transform it; reporting operates on normalized records. Keep these responsibilities separate when adding features. Never make an unavailable connector return sample or fabricated evidence.
