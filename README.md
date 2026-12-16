# Universal-Agent: Universal Social Intelligence Agent

A FastAPI and React dashboard for collecting authorized public social and web evidence,
classifying sentiment, identifying topics, and producing traceable intelligence reports.

## Project guides

These root-level guides explain the system by area:

- [Architecture](ARCHITECTURE.md)
- [API reference](API_REFERENCE.md)
- [Connector setup and coverage](CONNECTOR_GUIDE.md)
- [Reddit API setup and current status](REDDIT_API_README.md)
- [Configuration reference](CONFIGURATION.md)
- [Database schema](DATA_MODEL.md)
- [Search lifecycle](SEARCH_LIFECYCLE.md)
- [Query understanding](QUERY_UNDERSTANDING.md)
- [Relevance and verification](RELEVANCE_AND_VERIFICATION.md)
- [Sentiment and topics](SENTIMENT_AND_TOPICS.md)
- [Dashboard guide](DASHBOARD_GUIDE.md)
- [Reports and exports](REPORTS_AND_EXPORTS.md)
- [Local development](LOCAL_DEVELOPMENT.md)
- [Testing and evaluation](TESTING_AND_EVALUATION.md)
- [Security and privacy](SECURITY_AND_PRIVACY.md)
- [Deployment](DEPLOYMENT.md)
- [Known limitations](KNOWN_LIMITATIONS.md)

## Run the backend

```powershell
py -3.13 -m pip install -r requirements.txt
copy .env.example .env
py -3.13 -m uvicorn Universal_Agent:app --reload
```

Python 3.13 is recommended on this Windows environment. The dashboard is available at
`http://127.0.0.1:8000/`; the React TypeScript source is under `frontend/`.

The API documentation is available at `http://127.0.0.1:8000/docs`.

## Free hosted demo

The repository includes a Render Blueprint. See [Deployment](DEPLOYMENT.md) for setup steps and free-tier limitations, including temporary SQLite data and provider-key safety.

## Run the dashboard

```powershell
cd frontend
npm install
npm run dev
```

Open `http://127.0.0.1:5173`.

## Configuration

The application uses SQLite by default. Set `DATABASE_URL` to a PostgreSQL SQLAlchemy URL
for PostgreSQL. Configure only integrations you are authorized to use:

- `REDDIT_CLIENT_ID`, `REDDIT_CLIENT_SECRET`
- `X_BEARER_TOKEN`
- `INSTAGRAM_ACCESS_TOKEN`, `INSTAGRAM_USER_ID`
- `BITSCALE_API_KEY` (paid LinkedIn engagement searches)
- `YOUTUBE_API_KEY`
- `GOOGLE_API_KEY`, `GOOGLE_CSE_ID`
- `NEWSAPI_KEY`

Unconfigured or restricted platforms are reported as unavailable and return no fabricated evidence.
Bitscale returns LinkedIn engagement signals rather than full post text and consumes credits.

Reddit's connector is implemented but requires authorized API credentials. It is not operational until configured; see [Reddit API setup](REDDIT_API_README.md) for setup steps and the current account-side app-creation blocker.

## Exports

- JSON: `/api/reports/{search_id}/json`
- CSV: `/api/reports/{search_id}/csv`
- PDF: `/api/reports/{search_id}/pdf`

## Tests

```powershell
py -3.13 -m pytest tests -v
```
