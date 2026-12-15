# Security and privacy

## Public access

The dashboard and API are open to everyone; there is no sign-in or access key. Search and chat requests have process-local rate limits to discourage accidental overload, but they are not shared across multiple workers or instances. Do not treat this public demo as a private workspace or store sensitive information in it.

## Credentials

- Keep provider credentials in environment variables or a protected secret manager.
- `.env` is ignored by Git; `.env.example` contains blank placeholders.
- Rotate a token immediately if it is exposed.
- Never place secrets in screenshots, test fixtures, logs, or issue descriptions.
- Do not configure billable provider credentials on a public instance unless provider usage and quota exposure are understood.

## Authorized collection

Use official APIs or approved providers and follow their terms, rate limits, permitted-use, retention, and deletion rules. The project does not authorize bypassing authentication, CAPTCHAs, paywalls, or anti-bot controls.

Some adapters access only the configured user's own account media or a constrained API search window. Do not describe results as complete platform coverage.

## Data and evidence

Collected records may contain public user-generated content, author identifiers, URLs, and engagement values. Results are shared with anyone who can access this open service. Keep searches non-sensitive and follow applicable privacy rules.

The health endpoint returns only database readiness, not its connection URL. Search failures are logged server-side and expose a generic user-facing error. Connector failures are isolated and reported per platform. CSV exports prefix formula-like cells to reduce spreadsheet formula injection risk; the dashboard escapes collected text and only links to HTTP(S) sources.

## Scaling and production

The in-memory rate limiter is process-local. A service that adds multiple workers or instances needs shared rate limiting and a durable job queue. Add backups, retention controls, audit logs, monitoring, and data ownership controls before using this as an operational or sensitive-data system.
