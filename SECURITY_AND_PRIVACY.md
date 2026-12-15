# Security and privacy

## Credentials

- Keep live credentials in local environment variables or a protected secret manager.
- `.env` is ignored by Git; `.env.example` contains blank placeholders.
- Rotate a token immediately if it is exposed.
- Avoid placing secrets in screenshots, test fixtures, logs, or issue descriptions.

## Authorized collection

Use official APIs or approved providers and follow their terms, rate limits, permitted-use, retention, and deletion rules. The project does not authorize bypassing authentication, CAPTCHAs, paywalls, or anti-bot controls.

Some adapters access only the configured user's own account media or a constrained API search window. Do not describe results as complete platform coverage.

## Data minimization

Collected records may contain public user-generated content, author identifiers, URLs, and engagement values. Keep only data needed for the search purpose. Define retention and deletion practices before operating with real users or production data.

## Application hardening before deployment

The current service is a development-oriented baseline:

- CORS allows all origins.
- There is no user authentication or authorization.
- There is no per-user tenant isolation or ownership check on search IDs.
- Search results and exports are accessible to anyone who can reach the API and knows an ID.
- Database encryption, audit logging, rate limiting, and retention enforcement are not implemented.

Do not expose the service publicly until these controls are designed and added for the deployment context. Restrict CORS, protect secrets, use HTTPS, control API access, validate operational limits, and back up data securely.
