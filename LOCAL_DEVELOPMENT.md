# Local development

## Prerequisites

- Python 3.13 is recommended for the tested Windows setup.
- Node.js and npm are required for the React/Vite dashboard.
- Provider credentials are optional; without them, relevant connectors explicitly report unavailable status.

## Backend

From the repository root in PowerShell:

```powershell
py -3.13 -m pip install -r requirements.txt
Copy-Item .env.example .env
py -3.13 -m uvicorn Universal_Agent:app --reload
```

The SQLite database is created in the current working directory. Keep the backend launched from the repository root because its static asset mounts use project-relative directories.

Useful local endpoints:

- Dashboard: `http://127.0.0.1:8000/`
- OpenAPI UI: `http://127.0.0.1:8000/docs`
- Health: `http://127.0.0.1:8000/api/health`
- Platform setup state: `http://127.0.0.1:8000/api/platforms`

## React dashboard

```powershell
Set-Location frontend
npm install
npm run dev
```

The Vite server runs on port 5173 and proxies API requests to port 8000. `npm run build` performs the TypeScript build and Vite production bundling.

## Tests

Run backend tests from the project root:

```powershell
py -3.13 -m pytest tests -v
```

Type-check the frontend with:

```powershell
Set-Location frontend
npx tsc -b --pretty false
```

## Clean local state

The generated database, Python cache directories, pytest cache, frontend dependencies, and Vite output are ignored by Git. Do not delete the database unless you intend to discard local search history.
