# JobScope

JobScope is a full-stack job-market insights dashboard. It helps users
explore hiring demand, compare salary medians, and discover career roles using
country-aware data from a local Kaggle dataset and YubHub job listings.

## Features

- **Market:** View posting counts, skills demand, work modes, experience mix,
  and top cities. Choose a country with the Market page selector.
- **Jobs Reality:** Compare Kaggle salary medians by experience, city, and
  role. Use the role-and-experience estimator to explore typical pay and its
  interquartile range.
- **Careers:** Select skills to find matching roles and explore a map of role
  similarity based on shared skills.
- **Country-aware insights:** The selected country is kept in the URL and
  shared across pages. Statistics are calculated within that country unless
  the user selects all countries.
- **Automatic source selection:** The backend uses YubHub only when its latest
  refresh succeeded and at least 200 YubHub jobs are stored. Otherwise, it
  serves the Kaggle dataset as a fallback.

## Data sources and interpretation

The backend stores records from two sources separately:

1. The Kaggle dataset at
   `backend/data/raw/india_job_market_2024_2026.csv`.
2. The public [YubHub API](https://yubhub.co/developers/api-reference/).

Statistics from the two sources are not combined. YubHub is searched with
`q=India`; this is a text search, not a location filter. The API is refreshed
by a script or the admin refresh endpoint, never during a page request.

The Jobs Reality salary charts and estimator use Kaggle data filtered to the
selected country. Salary medians are shown in INR LPA; currencies and pay
periods are not converted or mixed. YubHub salary and skill fields may be
missing. The supplied Kaggle dataset is labeled synthetic or sample data and
is intended for demonstration.

Country filtering applies to all insight endpoints:

- If no country is selected, India is used when the active source has at least
  30 India postings; otherwise the most-populated known country is selected.
- `country=all` includes every country and returns a warning that the figures
  mix markets.
- Unknown-country rows are reported separately and are not included in the
  country selector.

## Technology

- **Frontend:** React, Vite, React Router
- **Backend:** Python 3.10, FastAPI, SQLAlchemy, pandas, NumPy, httpx
- **Database:** MySQL 8
- **Testing:** Vitest, ESLint, pytest

## Run locally

### Prerequisites

- Python 3.10
- Node.js and npm
- MySQL 8
- The dataset CSV at `backend/data/raw/india_job_market_2024_2026.csv`

### 1. Create the database

Start MySQL and create the database if it does not already exist:

```sql
CREATE DATABASE jobscope CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
```

### 2. Set up the backend

In PowerShell, from the repository root:

```powershell
Set-Location .\backend
python -m venv venv
.\venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt -r requirements-dev.txt
Copy-Item .env.example .env
```

Edit the local `backend/.env` and set `DB_HOST`, `DB_PORT`, `DB_USER`,
`DB_PASSWORD`, and `DB_NAME` for your MySQL instance. The example uses the
database name `jobscope`. Keep the real `.env` local; do not commit it.

Initialize the schema and load the supplied dataset:

```powershell
python -m scripts.init_db
python -m scripts.import_dataset
python -m scripts.update_job_countries
```

The import reads the CSV in place and is safe to repeat. Dataset rows are
assigned to India; recognized YubHub locations are mapped to a country and
uncertain locations remain unknown. More backend details are in
[backend/README.md](backend/README.md).

### 3. Start the backend

Keep the backend virtual environment active and run this from `backend`:

```powershell
python -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

The API is available at `http://localhost:8000`. Check it from another
PowerShell terminal:

```powershell
Invoke-RestMethod http://localhost:8000/health
Invoke-RestMethod http://localhost:8000/health/db
```

### 4. Start the frontend

Open a second terminal at the repository root:

```powershell
Set-Location .\frontend
npm install
Copy-Item .env.example .env
npm run dev
```

Open the Vite URL, normally `http://localhost:5173`. The frontend defaults to
the API at `http://localhost:8000`. To use another backend URL, set
`VITE_API_URL` in `frontend/.env` before starting Vite.

## Refresh YubHub data

Run a refresh from `backend` with the virtual environment active:

```powershell
python -m scripts.fetch_yubhub --page-limit 1
```

Increase `--page-limit` to fetch more pages. The script respects the API
request rate limit and stores the results in MySQL. A refresh can also be
requested while the backend is running:

```powershell
Invoke-RestMethod -Method Post `
  -Uri "http://127.0.0.1:8000/api/admin/refresh/yubhub?page_limit=1"
```

## API

| Method | Endpoint | Description |
| --- | --- | --- |
| `GET` | `/health` | Check API availability. |
| `GET` | `/health/db` | Check the MySQL connection. |
| `GET` | `/api/market?country=India` | Country-filtered market insights. |
| `GET` | `/api/jobs-reality?country=India` | Salary medians and estimator data. |
| `GET` | `/api/careers?country=India` | Country-filtered skills and career roles. |
| `GET` | `/api/sources` | Source counts and latest refresh status. |
| `POST` | `/api/admin/refresh/yubhub?page_limit=1` | Refresh YubHub data. |

The frontend does not send a `source` parameter. For debugging, the insight
endpoints accept `?source=dataset` or `?source=yubhub`. Country can be supplied
as `India`, `United%20States`, or `all`.

## Tests and checks

Run backend tests from `backend`:

```powershell
python -m pytest
```

Run frontend tests, lint, and production build from `frontend`:

```powershell
npm test
npm run lint
npm run build
```

## Future scope

- **JD Decoder:** Separates must-have skills from nice-to-haves, flags red-flag
  phrases, and estimates real seniority. Needs: full job description text.
- **Copy-Paste JD Detector:** Finds near-identical job descriptions posted by
  different companies, using text similarity. Needs: full job description
  text.
- **Requirement Inflation Index:** Shows how many entry-level postings ask for
  several years of experience. Needs: full job description text.
- **Ghost Job Detector:** Scores postings that stay open or keep reappearing
  without real hiring behind them. Needs: daily snapshots over several weeks.
- **Emerging Skill Radar:** Spots new tools in job posts before they go
  mainstream. Needs: months of continuous posting data.
- **Company Hiring Pulse:** Tracks hiring speed and repost rate per company as
  a health signal. Needs: posting history per company.
- **Smart Alerts:** Tells users when demand for a skill in their city jumps.
  Needs: live data and a scheduler.

The database stores `first_seen` and `last_seen` for every job so these
features can be built later.

