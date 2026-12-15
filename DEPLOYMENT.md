# Deployment

This repository is currently structured for local development. The following notes describe a safe starting point; they are not a claim that the project is production hardened.

## Free demo on Render

The repository includes a Render Blueprint in `render.yaml` configured for a free Python web service. `.python-version` pins Python 3.13.17 to avoid Render's newer default Python version being incompatible with older pinned native dependencies.

To create the service:

1. Sign in to Render and choose **New → Blueprint**.
2. Connect `PraneshKannan1203/Universal-Agent` and select the `main` branch.
3. Review the Blueprint; confirm the service plan is **Free** before creating it.
4. Wait for the first deploy, then open its `onrender.com` URL. `/api/health` is configured as the service health check.

Render's free web services sleep after 15 minutes without traffic and can take about a minute to wake. They have an ephemeral filesystem: the default SQLite database and all collected searches can be lost whenever the service restarts, redeploys, or sleeps. Render's free Postgres option is not a permanent replacement; its free databases expire after 30 days. Treat this as a demo, not durable production hosting.

The dashboard and API are intentionally open to everyone; there is no sign-in or access key. AI chat remains disabled until an OpenAI key is configured. Avoid adding billable provider keys to a public demo unless you understand the risk of other visitors consuming the provider quota.

## ASGI application

The ASGI application is `Universal_Agent:app`. A local command is:

```powershell
py -3.13 -m uvicorn Universal_Agent:app --host 127.0.0.1 --port 8000
```

For a hosted service, bind to the platform-provided interface/port and use an appropriate ASGI process manager.

## Database

SQLite is convenient for local development but may not suit multi-worker deployments. PostgreSQL is supported through SQLAlchemy when a compatible driver is installed. Add and test schema migrations before upgrading a persistent production database.

## Static assets

The FastAPI app serves paths under `app/public` and `frontend` using project-relative directories. Set the working directory to the project root or change asset paths to an explicit package-relative configuration before packaging the service.

## Background execution

Searches currently use FastAPI in-process background tasks. Deploying multiple API workers does not create a shared durable job queue. A production architecture should use a queue/worker system, persistent job state, retry/backoff policy, and bounded concurrency.

## Remaining hardening

Before multi-user or sensitive production use:

1. Add individual accounts, search ownership checks, and tenant isolation.
2. Move rate limiting to shared infrastructure if using multiple workers or instances.
3. Configure secret storage, HTTPS, logs, and privacy/retention policies.
4. Add database migrations, backups, and monitoring.
5. Confirm each data provider's production access and terms.
6. Test partial failures, worker restarts, and upstream rate limits.

## Health checks

`GET /api/health` checks database connectivity and returns no database URL. It does not check queue/worker availability or upstream provider state.
