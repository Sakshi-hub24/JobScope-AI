import json
from pathlib import Path
from typing import Any

from sqlalchemy import func, inspect, select, text
from sqlalchemy.orm import Session

from app.country import infer_country, normalize_country_name
from app.db import engine
from app.models import Job

YUBHUB_SEARCH_PATH = (
    Path(__file__).resolve().parents[1]
    / "data"
    / "raw"
    / "yubhub_search.json"
)


def ensure_country_column() -> None:
    """Add the nullable country column when the existing jobs table lacks it."""
    with engine.begin() as connection:
        columns = {column["name"] for column in inspect(connection).get_columns("jobs")}
        if "country" not in columns:
            connection.execute(text("ALTER TABLE jobs ADD COLUMN country VARCHAR(100) NULL"))


def _load_yubhub_search_rows() -> dict[str, dict[str, Any]]:
    """Index the local YubHub search records by their source job id."""
    if not YUBHUB_SEARCH_PATH.is_file():
        return {}

    payload = json.loads(YUBHUB_SEARCH_PATH.read_text(encoding="utf-8"))
    data = payload.get("data", payload) if isinstance(payload, dict) else payload
    rows = data.get("jobs", []) if isinstance(data, dict) else data
    if not isinstance(rows, list):
        raise ValueError("YubHub search data must contain a jobs list.")
    return {
        row["id"]: row
        for row in rows
        if isinstance(row, dict) and isinstance(row.get("id"), str)
    }


def _country_for_yubhub(job: Job, raw_job: dict[str, Any] | None) -> str | None:
    """Prefer a supplied API country; otherwise infer only from known location clues."""
    if raw_job is not None:
        country = raw_job.get("country")
        if isinstance(country, str) and country.strip():
            return normalize_country_name(country)
        location = raw_job.get("location")
        if isinstance(location, str) and location.strip():
            return infer_country(location)
    return infer_country(job.city)


def update_job_countries() -> dict[str, Any]:
    """Ensure the country column, backfill rows, and return source-country counts."""
    ensure_country_column()
    yubhub_rows = _load_yubhub_search_rows()

    with Session(engine) as session:
        with session.begin():
            jobs = session.scalars(select(Job)).all()
            for job in jobs:
                if job.source == "dataset":
                    job.country = "India"
                elif job.source == "yubhub":
                    job.country = _country_for_yubhub(
                        job,
                        yubhub_rows.get(job.source_job_id),
                    )

        grouped_counts = session.execute(
            select(Job.source, Job.country, func.count(Job.id))
            .group_by(Job.source, Job.country)
            .order_by(Job.source, Job.country)
        ).all()
        null_count = session.scalar(
            select(func.count(Job.id)).where(Job.country.is_(None))
        ) or 0

    return {
        "country_counts": [
            {
                "source": source,
                "country": country or "Unknown",
                "jobs_count": int(count),
            }
            for source, country, count in grouped_counts
        ],
        "null_country_rows": int(null_count),
    }


def main() -> None:
    result = update_job_countries()
    print("Jobs by source and country:")
    for row in result["country_counts"]:
        print(
            f"{row['source']}: {row['country']} - "
            f"{row['jobs_count']} jobs"
        )
    print(f"Rows with country NULL: {result['null_country_rows']}")


if __name__ == "__main__":
    main()
