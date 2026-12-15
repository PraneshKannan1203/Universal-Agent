# Deployment

This repository is currently structured for local development. The following notes describe a safe starting point; they are not a claim that the project is production hardened.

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

## Required hardening

Before public exposure:

1. Add authentication, authorization, and search ownership checks.
2. Restrict CORS to known origins.
3. Add request quotas and abuse protections.
4. Configure secret storage, HTTPS, logs, and privacy/retention policies.
5. Add database migrations, backups, and monitoring.
6. Confirm each data provider's production access and terms.
7. Test partial failures, worker restarts, and upstream rate limits.

## Health checks

`GET /api/health` is a basic process response. Add deeper readiness checks for database connectivity, queue/worker availability, and provider state as appropriate.
