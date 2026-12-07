from datetime import datetime
from typing import Any

import httpx
from sqlalchemy import delete, insert, select
from sqlalchemy.orm import Session

from app.db import engine
from app.models import Job, JobSkill, Skill, SourceRun
from app.skills import extract_skills
from app.sources.yubhub import YubHubAPIError, YubHubAdapter
from app.storage import upsert_jobs, upsert_skills


class YubHubRefreshError(RuntimeError):
    """Raised when a YubHub refresh fails after recording its source run."""


def _start_run() -> int:
    """Create and commit a running source-run record."""
    with Session(engine) as session:
        with session.begin():
            run = SourceRun(
                source="yubhub",
                started_at=datetime.utcnow(),
                status="running",
                jobs_added=0,
                jobs_updated=0,
            )
            session.add(run)
            session.flush()
            return run.id


def _finish_failed_run(run_id: int, error_message: str) -> None:
    """Mark a failed API run and keep its error for source status."""
    with Session(engine) as session:
        with session.begin():
            run = session.get(SourceRun, run_id)
            if run is None:
                raise RuntimeError(f"YubHub source run {run_id} was not found.")
            run.status = "failed"
            run.finished_at = datetime.utcnow()
            run.error_message = error_message


def refresh_yubhub(query: str = "India", page_limit: int = 1) -> dict[str, int]:
    """Fetch YubHub records, upsert them, and record the completed run."""
    adapter = YubHubAdapter(query=query, page_limit=page_limit)
    run_id = _start_run()
    try:
        raw_jobs = adapter.fetch()
        normalized_by_id: dict[str, dict[str, Any]] = {}
        for raw in raw_jobs:
            job = adapter.normalize(raw)
            normalized_by_id[job["source_job_id"]] = job
    except (httpx.HTTPError, YubHubAPIError) as error:
        _finish_failed_run(run_id, str(error))
        raise YubHubRefreshError(str(error)) from error
    finally:
        adapter.close()

    normalized_jobs = list(normalized_by_id.values())
    source_ids = [job["source_job_id"] for job in normalized_jobs]
    seen_at = datetime.utcnow()

    with Session(engine) as session:
        with session.begin():
            run = session.get(SourceRun, run_id)
            if run is None:
                raise RuntimeError(f"YubHub source run {run_id} was not found.")

            known_skills = list(session.scalars(select(Skill.name)))
            for job in normalized_jobs:
                job["skills"] = extract_skills(
                    job["title"],
                    job["description"],
                    known_skills,
                    job["provided_skills"],
                )

            existing_ids = set()
            if source_ids:
                existing_ids = set(
                    session.scalars(
                        select(Job.source_job_id).where(
                            Job.source == "yubhub",
                            Job.source_job_id.in_(source_ids),
                        )
                    )
                )
            jobs_added = sum(job_id not in existing_ids for job_id in source_ids)
            jobs_updated = len(source_ids) - jobs_added

            job_values = []
            skill_names_by_key: dict[str, str] = {}
            for job in normalized_jobs:
                job_values.append(
                    {
                        key: value
                        for key, value in {
                            **job,
                            "first_seen": seen_at,
                            "last_seen": seen_at,
                        }.items()
                        if key not in {"provided_skills", "skills"}
                    }
                )
                for skill in job["skills"]:
                    skill_names_by_key.setdefault(skill.casefold(), skill)

            skill_names = sorted(skill_names_by_key.values(), key=str.casefold)
            upsert_jobs(session, job_values)
            upsert_skills(session, skill_names)

            job_id_by_source_id = {}
            skill_id_by_name = {}
            if source_ids:
                job_id_by_source_id = dict(
                    session.execute(
                        select(Job.source_job_id, Job.id).where(
                            Job.source == "yubhub",
                            Job.source_job_id.in_(source_ids),
                        )
                    ).all()
                )
            if skill_names:
                skill_id_by_name = {
                    name.casefold(): skill_id
                    for name, skill_id in session.execute(
                        select(Skill.name, Skill.id).where(
                            Skill.name.in_(skill_names)
                        )
                    )
                }

            job_ids = list(job_id_by_source_id.values())
            if job_ids:
                session.execute(
                    delete(JobSkill).where(JobSkill.job_id.in_(job_ids))
                )

            links: list[dict[str, int]] = []
            for job in normalized_jobs:
                job_id = job_id_by_source_id[job["source_job_id"]]
                for skill in job["skills"]:
                    skill_id = skill_id_by_name[skill.casefold()]
                    links.append({"job_id": job_id, "skill_id": skill_id})
            if links:
                session.execute(insert(JobSkill), links)

            run.jobs_added = jobs_added
            run.jobs_updated = jobs_updated
            run.status = "success"
            run.finished_at = datetime.utcnow()

    return {
        "run_id": run_id,
        "jobs_fetched": len(normalized_jobs),
        "jobs_added": jobs_added,
        "jobs_updated": jobs_updated,
    }
