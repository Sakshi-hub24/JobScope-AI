# JobScope backend

The backend is a FastAPI service backed by MySQL 8. Its only data sources are
the local dataset CSV and the public YubHub API. Both sources are stored in
MySQL and kept separate when insight endpoints calculate statistics.

## Requirements

- Python 3.10
- MySQL 8 with a `jobscope` database
- The dataset at `backend/data/raw/india_job_market_2024_2026.csv`

## Setup (PowerShell)

From the repository root:

```powershell
Set-Location .\backend
python -m venv venv
.\venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
Copy-Item .env.example .env
```

Edit the local `backend/.env` with the MySQL `DB_HOST`, `DB_PORT`, `DB_USER`,
`DB_PASSWORD`, and `DB_NAME` values. Keep the database user as `root` for the
local MySQL setup. `.env` is ignored by Git; do not print or commit it.

Create the database once in MySQL if it does not already exist:

```sql
CREATE DATABASE jobscope CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
```

Create the application tables:

```powershell
python -m scripts.init_db
```

## Load the local dataset

The importer reads the CSV in place; it does not copy or download it. Import
the jobs and skills into MySQL with:

```powershell
python -m scripts.import_dataset
```

Add or backfill the nullable country column at any time with this safe,
re-runnable command:

```powershell
python -m scripts.update_job_countries
```

Dataset jobs are assigned to India. YubHub jobs use an API country when
available, otherwise only recognized country names, Indian cities, or US state
codes are inferred; uncertain locations remain unknown. The command reports
job counts by source and country, including unknown rows.

The import is safe to repeat and records each run in `source_runs`. Verify the
expected dataset and skill counts in MySQL:

```sql
SELECT COUNT(*) FROM jobs WHERE source = 'dataset';
SELECT COUNT(*) FROM skills;
```

Expected counts for the supplied dataset are 5,000 jobs and 109 skills.

## Fetch YubHub jobs

YubHub is public and does not require an API key. The adapter searches with
`q=India`; this is a text search, not a location filter. The API limits search
requests to 30 per minute, so the adapter spaces all requests by at least 2.5
seconds. Each search result also requires a detail request.

Run a one-page refresh (up to 30 search results):

```powershell
python -m scripts.fetch_yubhub --page-limit 1
```

Increase `--page-limit` to fetch more pages. The script upserts records by
source and source job ID, updates `last_seen`, preserves `first_seen` for
existing rows, and records the result in `source_runs`. API failures are
recorded as failed runs and reported without stopping the FastAPI process.

The same refresh can be requested while the server is running:

```powershell
Invoke-RestMethod -Method Post `
  -Uri "http://127.0.0.1:8000/api/admin/refresh/yubhub?page_limit=1"
```

## Run the API

From the `backend` directory with the virtual environment active:

```powershell
python -m uvicorn app.main:app --reload
```

Check the service and database:

```powershell
Invoke-RestMethod http://127.0.0.1:8000/health
Invoke-RestMethod http://127.0.0.1:8000/health/db
```

## Endpoints

| Method | Path | Purpose |
| --- | --- | --- |
| `GET` | `/health` | Check that the API is running. |
| `GET` | `/health/db` | Check the MySQL connection. |
| `GET` | `/api/market` | Market insights. |
| `GET` | `/api/jobs-reality` | Salary, competition, and estimator insights. |
| `GET` | `/api/careers` | Skill and role-map insights. |
| `GET` | `/api/sources` | Job counts and latest run status for each source. |
| `POST` | `/api/admin/refresh/yubhub?page_limit=1` | Refresh YubHub data. |

The frontend calls the three insight endpoints without a source parameter.
Without a debug override, the backend uses YubHub when its latest refresh has
status `success` and at least 200 YubHub jobs are stored; otherwise it uses the
dataset and sets `fallback=true`. `?source=dataset` or `?source=yubhub` remains
available for debugging. A response reports `source`, `fetched_at`, `fallback`,
and existing `meta` fields. Statistics never combine the two sources. Salary
values are not converted between currencies or periods; INR/LPA, USD/year, and
USD/hour statistics are kept separate.

Each insight endpoint accepts `?country=India`, `?country=United%20States`, or
`?country=all`. If omitted, it selects India when the active source has at least
30 India rows; otherwise it selects the best-populated known country. The
response includes the selected `country`, available `countries`, and
`country_rows`. Null-country jobs are reported separately as `Unknown` and
excluded from country choices. `country=all` includes every row and returns a
warning that the figures mix countries.

The careers role-map uses KMeans when scikit-learn is installed. Without it,
role cluster values are `0`.

## Frontend connection

The frontend defaults to `http://localhost:8000`. Set `VITE_API_URL` in
`frontend/.env` only when the backend runs at a different base URL. Start the
frontend from its directory with:

```powershell
npm run dev
```
