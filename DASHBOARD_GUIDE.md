# Dashboard guide

The project includes two dashboard implementations that consume the same backend API.

## React and TypeScript dashboard

The richer interface is in `frontend/src/`. It uses React, TypeScript, Vite, and Lucide icons. In development, the Vite server proxies `/api` to `http://127.0.0.1:8000`.

Start the backend from the project root, then in another terminal:

```powershell
Set-Location frontend
npm install
npm run dev
```

Open `http://127.0.0.1:5173`.

The UI provides a query box, date/sentiment/platform selectors, recent queries stored in browser local storage, progress polling, summary metrics, sentiment counts, topics, platform availability, source links, and export links.

The **Bulk Search** view accepts CSV, TXT, and XLSX query lists (up to 25 unique queries and 2 MB per upload). It reports each query separately and offers individual and combined CSV exports. Searches run sequentially through the selected connectors.

The **AI Chat** view provides a general conversational assistant. It requires `OPENAI_API_KEY` on the backend. The browser keeps chat history in component memory for that session and submits it to `/api/chat`; refreshing the page clears the conversation. Chat answers do not perform live social searches and must not be presented as collected evidence.

## FastAPI-served fallback

The compact plain JavaScript interface is in `app/public/` and is served at `/` by FastAPI. It avoids requiring the Vite development server and is useful for a simple local launch.

The fallback dashboard also contains the Search and AI Chat views and uses the same chat status and completion endpoints.

## Important behavior

The interface reports the data the API returns; it does not create evidence locally. A configured source can still fail at request time. Check platform status and source links before interpreting a report.

Date range and language are currently sent to the API but are not applied consistently by connectors. The dashboard should not imply that these filters provide complete historical or multilingual coverage.

## Extending the dashboard

Keep API response types aligned with backend schemas. Add loading, empty, partial-source, and error states when introducing a new endpoint. Preserve source URLs and distinguish collected records from summaries or derived metrics.
