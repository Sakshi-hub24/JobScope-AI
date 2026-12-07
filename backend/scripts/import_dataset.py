from datetime import datetime
from decimal import Decimal
from pathlib import Path
from typing import Any

import pandas as pd
from sqlalchemy import delete, insert, select
from sqlalchemy.orm import Session

from app.db import engine
from app.models import Job, JobSkill, Skill, SourceRun
from app.storage import upsert_jobs, upsert_skills

DATASET_PATH = (
    Path(__file__).resolve().parents[1]
    / "data"
    / "raw"
    / "india_job_market_2024_2026.csv"
)
SOURCE = "dataset"
BATCH_SIZE = 500
REQUIRED_COLUMNS = {
    "Job_ID",
    "Job_Title",
    "Company",
    "Company_Type",
    "Industry",
    "City",
    "Location_Tier",
    "Experience_Level",
    "Job_Type",
    "Work_Mode",
    "Salary_LPA",
    "Skills_Required",
    "Education_Required",
    "Openings",
    "Applicants",
    "Company_Rating",
    "Date_Posted",
}


def clean_text(value: Any) -> str | None:
    """Trim a CSV value and convert blanks to None."""
    if pd.isna(value):
        return None
    text = str(value).strip()
    return text or None


def parse_decimal(value: Any) -> Decimal | None:
    """Convert a present numeric CSV value to Decimal."""
    text = clean_text(value)
    return Decimal(text) if text is not None else None


def parse_integer(value: Any, column: str, job_id: str) -> int | None:
    """Convert an optional whole-number CSV value to int."""
    number = parse_decimal(value)
    if number is None:
        return None
    if number != number.to_integral_value():
        raise ValueError(f"{column} is not a whole number for job {job_id}.")
    return int(number)


def parse_date(value: Any) -> datetime | None:
    """Parse a present CSV date or return None for a blank value."""
    text = clean_text(value)
    if text is None:
        return None
    return pd.to_datetime(text, errors="raise").to_pydatetime()


def split_skills(value: Any) -> list[str]:
    """Split comma-separated skills and trim each name."""
    text = clean_text(value)
    if text is None:
        return []
    return [item.strip() for item in text.split(",") if item.strip()]


def make_job_values(row: dict[str, Any], seen_at: datetime) -> dict[str, object]:
    """Map one dataset row to the shared jobs table."""
    job_id = clean_text(row["Job_ID"])
    if job_id is None:
        raise ValueError("A dataset row has a blank Job_ID.")

    salary = parse_decimal(row["Salary_LPA"])
    return {
        "source": SOURCE,
        "source_job_id": job_id,
        "country": "India",
        "title": clean_text(row["Job_Title"]),
        "company": clean_text(row["Company"]),
        "city": clean_text(row["City"]),
        "work_mode": clean_text(row["Work_Mode"]),
        "experience_level": clean_text(row["Experience_Level"]),
        "education": clean_text(row["Education_Required"]),
        "company_type": clean_text(row["Company_Type"]),
        "industry": clean_text(row["Industry"]),
        # A single reported salary is stored as the same lower and upper value.
        "salary_min": salary,
        "salary_max": salary,
        "salary_currency": "INR",
        "salary_period": "LPA",
        "posted_at": parse_date(row["Date_Posted"]),
        "first_seen": seen_at,
        "last_seen": seen_at,
        "applicants": parse_integer(row["Applicants"], "Applicants", job_id),
        "openings": parse_integer(row["Openings"], "Openings", job_id),
        "description": None,
        "url": None,
    }


def load_dataset() -> tuple[list[dict[str, Any]], list[str]]:
    """Read and validate the source CSV before writing to MySQL."""
    if not DATASET_PATH.is_file():
        raise FileNotFoundError(f"Dataset not found: {DATASET_PATH}")

    frame = pd.read_csv(DATASET_PATH, encoding="utf-8-sig", dtype={"Job_ID": str})
    missing_columns = REQUIRED_COLUMNS.difference(frame.columns)
    if missing_columns:
        missing = ", ".join(sorted(missing_columns))
        raise ValueError(f"Dataset is missing required columns: {missing}")

    rows = frame.to_dict(orient="records")
    if not rows:
        raise ValueError("Dataset contains no job rows.")

    job_ids = [clean_text(row["Job_ID"]) for row in rows]
    if any(job_id is None for job_id in job_ids):
        raise ValueError("Dataset contains a blank Job_ID.")
    valid_job_ids = [job_id for job_id in job_ids if job_id is not None]
    if len(set(valid_job_ids)) != len(valid_job_ids):
        raise ValueError("Dataset contains duplicate Job_ID values.")

    skill_names = sorted(
        {
            skill
            for row in rows
            for skill in split_skills(row["Skills_Required"])
        }
    )
    return rows, skill_names


def import_dataset() -> tuple[int, int, int]:
    """Upsert jobs, skills, links, and a successful source-run record."""
    rows, skill_names = load_dataset()
    seen_at = datetime.utcnow()
    job_values = [make_job_values(row, seen_at) for row in rows]
    source_ids = [str(value["source_job_id"]) for value in job_values]

    with Session(engine) as session:
        with session.begin():
            run = SourceRun(
                source=SOURCE,
                started_at=seen_at,
                status="running",
                jobs_added=0,
                jobs_updated=0,
            )
            session.add(run)
            session.flush()

            existing_ids = set(
                session.scalars(
                    select(Job.source_job_id).where(
                        Job.source == SOURCE,
                        Job.source_job_id.in_(source_ids),
                    )
                )
            )
            jobs_added = sum(job_id not in existing_ids for job_id in source_ids)
            jobs_updated = len(source_ids) - jobs_added
            upsert_jobs(session, job_values)
            upsert_skills(session, skill_names)

            job_id_by_source_id = dict(
                session.execute(
                    select(Job.source_job_id, Job.id).where(
                        Job.source == SOURCE,
                        Job.source_job_id.in_(source_ids),
                    )
                ).all()
            )
            skill_id_by_name = {
                name.casefold(): skill_id
                for name, skill_id in session.execute(
                    select(Skill.name, Skill.id).where(Skill.name.in_(skill_names))
                )
            }

            dataset_job_ids = list(job_id_by_source_id.values())
            session.execute(
                delete(JobSkill).where(JobSkill.job_id.in_(dataset_job_ids))
            )
            links: list[dict[str, int]] = []
            for row in rows:
                source_job_id = clean_text(row["Job_ID"])
                if source_job_id is None:
                    raise ValueError("A dataset row has a blank Job_ID.")
                job_id = job_id_by_source_id[source_job_id]
                linked_skill_ids: set[int] = set()
                for name in split_skills(row["Skills_Required"]):
                    skill_id = skill_id_by_name.get(name.casefold())
                    if skill_id is None:
                        raise ValueError(f"Skill was not inserted: {name}")
                    linked_skill_ids.add(skill_id)
                links.extend(
                    {"job_id": job_id, "skill_id": skill_id}
                    for skill_id in linked_skill_ids
                )

            for start in range(0, len(links), BATCH_SIZE):
                session.execute(insert(JobSkill), links[start : start + BATCH_SIZE])

            run.jobs_added = jobs_added
            run.jobs_updated = jobs_updated
            run.status = "success"
            run.finished_at = datetime.utcnow()

    return len(rows), jobs_added, jobs_updated


def main() -> None:
    """Import the local dataset and print a concise result."""
    rows, jobs_added, jobs_updated = import_dataset()
    print(f"Dataset rows processed: {rows}")
    print(f"Jobs added: {jobs_added}; jobs updated: {jobs_updated}")


if __name__ == "__main__":
    main()
