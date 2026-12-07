from collections import Counter
from dataclasses import dataclass
from datetime import datetime, timezone
from statistics import median
from typing import Any

import numpy as np
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.db import engine
from app.models import Job, JobSkill, Skill, SourceRun
from app.settings import MIN_COUNTRY_POSTINGS, YUBHUB_MIN_JOBS

FRESHER_LEVEL = "Fresher (0-1 yr)"
EXPERIENCE_ORDER = (
    "Fresher (0-1 yr)",
    "Junior (1-3 yrs)",
    "Mid (3-6 yrs)",
    "Senior (6-10 yrs)",
    "Lead (10+ yrs)",
)
MARKET_DATASET_NOTE = (
    "Dataset appears to be synthetic or sample data; shown for demonstration."
)
JOBS_DATASET_NOTE = (
    "Dataset appears synthetic or sample data. Values are medians and averages computed from it."
)
MARKET_DATASET_LABEL = "Kaggle: India Tech Jobs 2024-2026 | Salary & Skills"


@dataclass
class InsightData:
    """Source-isolated job rows and their linked skills."""

    source: str
    jobs: list[dict[str, Any]]
    skills_by_job: dict[int, set[str]]
    fetched_at: str | None
    fallback_note: str | None
    fallback: bool
    country: str
    countries: list[dict[str, Any]]
    country_rows: int
    unknown_country_rows: int
    country_note: str | None


def _iso_timestamp(value: datetime | None) -> str | None:
    """Format a stored UTC timestamp for JSON responses."""
    if value is None:
        return None
    if value.tzinfo is None:
        value = value.replace(tzinfo=timezone.utc)
    return value.astimezone(timezone.utc).isoformat().replace("+00:00", "Z")


def _round_number(value: float, places: int = 1) -> float:
    """Round output values to the requested number of decimal places."""
    return round(value, places)


def load_insight_data(
    requested_source: str | None = None,
    requested_country: str | None = None,
) -> InsightData:
    """Load one source and its run metadata without mixing data."""
    if requested_source not in (None, "dataset", "yubhub"):
        raise ValueError("source must be either 'dataset' or 'yubhub'.")

    with Session(engine) as session:
        live_count = session.scalar(
            select(func.count(Job.id)).where(Job.source == "yubhub")
        ) or 0
        latest_yubhub_run = session.scalar(
            select(SourceRun)
            .where(SourceRun.source == "yubhub")
            .order_by(SourceRun.started_at.desc(), SourceRun.id.desc())
            .limit(1)
        )
        latest_yubhub_success = session.scalar(
            select(SourceRun)
            .where(SourceRun.source == "yubhub", SourceRun.status == "success")
            .order_by(SourceRun.finished_at.desc(), SourceRun.id.desc())
            .limit(1)
        )
        has_usable_yubhub = (
            latest_yubhub_run is not None
            and latest_yubhub_run.status == "success"
            and live_count >= YUBHUB_MIN_JOBS
        )
        source = requested_source or (
            "yubhub" if has_usable_yubhub else "dataset"
        )
        fallback_note = None
        if requested_source is None and source == "dataset":
            fallback_note = (
                f"Using dataset because YubHub has {live_count} jobs; "
                f"at least {YUBHUB_MIN_JOBS} are required."
            )

        country_counts = session.execute(
            select(Job.country, func.count(Job.id))
            .where(Job.source == source, Job.country.is_not(None))
            .group_by(Job.country)
        ).all()
        countries = [
            {"name": name, "job_count": int(count)}
            for name, count in sorted(
                country_counts,
                key=lambda row: (-row[1], row[0].casefold()),
            )
        ]
        unknown_country_rows = session.scalar(
            select(func.count(Job.id)).where(
                Job.source == source,
                Job.country.is_(None),
            )
        ) or 0

        country_counts_by_name = {
            entry["name"]: entry["job_count"] for entry in countries
        }
        if requested_country is None:
            if country_counts_by_name.get("India", 0) >= MIN_COUNTRY_POSTINGS:
                country = "India"
            elif countries:
                country = countries[0]["name"]
            else:
                country = "all"
        else:
            country = requested_country

        job_query = select(Job).where(Job.source == source)
        if country != "all":
            job_query = job_query.where(Job.country == country)
        job_rows = session.scalars(job_query.order_by(Job.id)).all()
        jobs = [
            {
                "id": job.id,
                "source": job.source,
                "source_job_id": job.source_job_id,
                "title": job.title,
                "company": job.company,
                "city": job.city,
                "work_mode": job.work_mode,
                "experience_level": job.experience_level,
                "education": job.education,
                "company_type": job.company_type,
                "industry": job.industry,
                "salary_min": job.salary_min,
                "salary_max": job.salary_max,
                "salary_currency": job.salary_currency,
                "salary_period": job.salary_period,
                "posted_at": job.posted_at,
                "applicants": job.applicants,
                "openings": job.openings,
            }
            for job in job_rows
        ]
        job_ids = [job["id"] for job in jobs]
        skills_by_job: dict[int, set[str]] = {}
        if job_ids:
            skill_rows = session.execute(
                select(JobSkill.job_id, Skill.name)
                .join(Skill, Skill.id == JobSkill.skill_id)
                .where(JobSkill.job_id.in_(job_ids))
            ).all()
            for job_id, name in skill_rows:
                skills_by_job.setdefault(job_id, set()).add(name)

        if source == "yubhub":
            fetched_at = (
                _iso_timestamp(latest_yubhub_success.finished_at)
                if latest_yubhub_success is not None
                else None
            )
        else:
            posted_dates = [
                job.posted_at
                for job in job_rows
                if job.posted_at is not None
            ]
            fetched_at = _iso_timestamp(max(posted_dates)) if posted_dates else None

    country_rows = len(job_rows)
    if country == "all":
        country_note = "Mixes countries, so treat as a rough guide."
    elif country_rows < MIN_COUNTRY_POSTINGS:
        country_note = (
            f"Only {country_rows} postings for {country}, "
            "so figures may be unreliable"
        )
    else:
        country_note = None

    return InsightData(
        source=source,
        jobs=jobs,
        skills_by_job=skills_by_job,
        fetched_at=fetched_at,
        fallback_note=fallback_note,
        fallback=requested_source is None and source == "dataset",
        country=country,
        countries=countries,
        country_rows=country_rows,
        unknown_country_rows=int(unknown_country_rows),
        country_note=country_note,
    )


def _salary_lpa(job: dict[str, Any]) -> float | None:
    """Return a salary only when the stored amount is explicitly INR per LPA."""
    currency = job.get("salary_currency")
    period = job.get("salary_period")
    if not isinstance(currency, str) or currency.casefold() != "inr":
        return None
    if not isinstance(period, str) or period.casefold() != "lpa":
        return None

    minimum = job.get("salary_min")
    maximum = job.get("salary_max")
    if minimum is None or maximum is None:
        return None
    return (float(minimum) + float(maximum)) / 2


def _salary_unit(job: dict[str, Any]) -> str | None:
    """Identify a supported salary unit without combining currencies or periods."""
    currency = job.get("salary_currency")
    period = job.get("salary_period")
    if not isinstance(currency, str) or not isinstance(period, str):
        return None
    currency = currency.casefold()
    period = period.casefold()
    if currency == "inr" and period == "lpa":
        return "INR/LPA"
    if currency == "usd" and period in {"year", "yearly", "annual", "annually"}:
        return "USD/year"
    if currency == "usd" and period in {"hour", "hourly"}:
        return "USD/hour"
    return None


def _salary_amount(job: dict[str, Any]) -> float | None:
    """Return a midpoint only for records with both salary bounds and a known unit."""
    if _salary_unit(job) is None:
        return None
    minimum = job.get("salary_min")
    maximum = job.get("salary_max")
    if minimum is None or maximum is None:
        return None
    return (float(minimum) + float(maximum)) / 2


def _group_jobs(
    jobs: list[dict[str, Any]],
    field: str,
    exclude_remote: bool = False,
) -> dict[str, list[dict[str, Any]]]:
    """Group jobs by a present text field."""
    groups: dict[str, list[dict[str, Any]]] = {}
    for job in jobs:
        value = job.get(field)
        if not isinstance(value, str) or not value.strip():
            continue
        name = value.strip()
        if exclude_remote and name.casefold() == "remote":
            continue
        groups.setdefault(name, []).append(job)
    return groups


def _ordered_levels(groups: dict[str, Any]) -> list[str]:
    """Sort known dataset experience levels before any source-specific levels."""
    order = {name: index for index, name in enumerate(EXPERIENCE_ORDER)}
    return sorted(groups, key=lambda name: (order.get(name, len(order)), name.casefold()))


def _skill_counts(data: InsightData) -> Counter[str]:
    """Count each linked skill once for each selected-source job."""
    counts: Counter[str] = Counter()
    for job in data.jobs:
        counts.update(data.skills_by_job.get(job["id"], set()))
    return counts


def _skill_rows(data: InsightData, limit: int | None = None) -> list[dict[str, Any]]:
    """Build skill counts and posting shares for the selected source."""
    postings = len(data.jobs)
    counts = _skill_counts(data)
    names = sorted(counts, key=lambda name: (-counts[name], name.casefold()))
    if limit is not None:
        names = names[:limit]
    return [
        {
            "name": name,
            "job_count": counts[name],
            "share_pct": _round_number(counts[name] / postings * 100) if postings else 0,
        }
        for name in names
    ]


def _salary_groups(
    groups: dict[str, list[dict[str, Any]]],
    sort_by_salary: bool = True,
    limit: int | None = None,
) -> list[dict[str, Any]]:
    """Build named job counts and salary medians for grouped records."""
    rows = [
        {
            "name": name,
            "job_count": len(group),
            **_salary_metrics(group),
        }
        for name, group in groups.items()
    ]
    if sort_by_salary:
        rows.sort(
            key=lambda row: (
                row["median_salary_lpa"] is None,
                -(row["median_salary_lpa"] or 0),
                row["name"].casefold(),
            )
        )
    else:
        rows.sort(key=lambda row: -row["job_count"])
    return rows[:limit] if limit is not None else rows


def _count_rows(
    groups: dict[str, list[dict[str, Any]]],
    limit: int | None = None,
) -> list[dict[str, Any]]:
    """Build named counts without adding unrelated salary fields."""
    rows = [
        {"name": name, "job_count": len(group)}
        for name, group in groups.items()
    ]
    rows.sort(key=lambda row: (-row["job_count"], row["name"].casefold()))
    return rows[:limit] if limit is not None else rows


def _compose_note(
    data: InsightData,
    include_competition: bool = False,
    include_education: bool = False,
    include_fresher: bool = False,
    include_salary_context: bool = False,
) -> str | None:
    """Explain source fallback and unavailable YubHub measurements."""
    notes = [
        note
        for note in (data.country_note, data.fallback_note)
        if note is not None
    ]
    if data.source == "yubhub":
        if not any(data.skills_by_job.values()):
            notes.append("YubHub records do not include usable skill data.")
        if not _group_jobs(data.jobs, "city"):
            notes.append("YubHub records do not include city data.")
        if not _group_jobs(data.jobs, "work_mode"):
            notes.append("YubHub records do not include work-mode data.")
        if not _group_jobs(data.jobs, "industry"):
            notes.append("YubHub records do not include industry data.")
        if not _group_jobs(data.jobs, "title"):
            notes.append("YubHub records do not include job-title data.")
        if include_salary_context:
            salary_scope = "all countries" if data.country == "all" else data.country
            notes.append(
                f"Salary medians on this page use Kaggle data for {salary_scope}."
            )
        if include_competition and not any(
            job.get("applicants") is not None and job.get("openings") for job in data.jobs
        ):
            notes.append("YubHub records do not include applicants and openings.")
        if include_education and not any(job.get("education") for job in data.jobs):
            notes.append("YubHub records do not include education requirements.")
        if include_fresher and not any(
            job.get("experience_level") == FRESHER_LEVEL for job in data.jobs
        ):
            notes.append(
                "YubHub experience labels do not identify the dataset's fresher band."
            )
    return " ".join(notes) or None


def _with_response_metadata(
    response: dict[str, Any],
    data: InsightData,
    note: str | None,
) -> dict[str, Any]:
    """Append the selected source and refresh metadata to a response."""
    response.update(
        {
            "source": data.source,
            "fetched_at": data.fetched_at,
            "fallback": data.fallback,
            "country": data.country,
            "countries": data.countries,
            "country_rows": data.country_rows,
            "unknown_country": {
                "name": "Unknown",
                "job_count": data.unknown_country_rows,
            },
            "note": note,
        }
    )
    return response


def build_market(
    requested_source: str | None = None,
    requested_country: str | None = None,
) -> dict[str, Any]:
    """Build the market response from one selected source."""
    data = load_insight_data(requested_source, requested_country)
    jobs = data.jobs
    skill_rows = _skill_rows(data)
    city_groups = _group_jobs(jobs, "city", exclude_remote=True)
    experience_groups = _group_jobs(jobs, "experience_level")
    work_modes = Counter(
        job["work_mode"].strip()
        for job in jobs
        if isinstance(job.get("work_mode"), str) and job["work_mode"].strip()
    )
    dates = [job["posted_at"] for job in jobs if job.get("posted_at") is not None]
    remote_count = sum(
        isinstance(job.get("work_mode"), str)
        and job["work_mode"].strip().casefold() == "remote"
        for job in jobs
    )
    note = _compose_note(data)
    response = {
        "meta": {
            "source": MARKET_DATASET_LABEL if data.source == "dataset" else "YubHub public API",
            "note": MARKET_DATASET_NOTE if data.source == "dataset" else (note or ""),
        },
        "stats": {
            "postings": len(jobs),
            "skills": len(skill_rows),
            "cities": len(city_groups),
            "remote_share_pct": (
                _round_number(remote_count / len(jobs) * 100) if jobs else None
            ),
            **_salary_metrics(jobs),
            "date_from": min(dates).strftime("%Y-%m-%d") if dates else None,
            "date_to": max(dates).strftime("%Y-%m-%d") if dates else None,
        },
        "top_skills": skill_rows[:15],
        "skills_all": skill_rows,
        "work_mode": [
            {"name": name, "job_count": count}
            for name, count in sorted(
                work_modes.items(),
                key=lambda item: (-item[1], item[0].casefold()),
            )
        ],
        "cities": _salary_groups(city_groups, sort_by_salary=False, limit=10),
        "experience": [
            {
                "name": name,
                "job_count": len(experience_groups[name]),
                **_salary_metrics(experience_groups[name]),
            }
            for name in _ordered_levels(experience_groups)
        ],
        "industries": _count_rows(
            _group_jobs(jobs, "industry"),
            limit=8,
        ),
    }
    return _with_response_metadata(response, data, note)


def _skill_premiums(data: InsightData) -> list[dict[str, Any]]:
    """Compare skill salaries with their title-and-level medians."""
    grouped: dict[tuple[str, str], list[float]] = {}
    for job in data.jobs:
        title = job.get("title")
        level = job.get("experience_level")
        salary = _salary_lpa(job)
        if isinstance(title, str) and isinstance(level, str) and salary is not None:
            grouped.setdefault((title, level), []).append(salary)
    baselines = {key: median(values) for key, values in grouped.items()}

    counts = _skill_counts(data)
    premiums: dict[str, list[float]] = {}
    for job in data.jobs:
        title = job.get("title")
        level = job.get("experience_level")
        salary = _salary_lpa(job)
        if not isinstance(title, str) or not isinstance(level, str) or salary is None:
            continue
        baseline = baselines.get((title, level))
        if baseline is None or baseline == 0:
            continue
        premium_pct = (salary - baseline) / baseline * 100
        for skill in data.skills_by_job.get(job["id"], set()):
            premiums.setdefault(skill, []).append(premium_pct)

    rows = [
        {
            "name": skill,
            "job_count": count,
            "premium_pct": _round_number(
                sum(premiums[skill]) / len(premiums[skill])
            ),
        }
        for skill, count in counts.items()
        if count >= 100 and premiums.get(skill)
    ]
    return sorted(
        rows,
        key=lambda row: (-row["premium_pct"], -row["job_count"]),
    )[:10]


def _fresher_stats(data: InsightData) -> dict[str, Any]:
    """Build the dataset's explicitly labeled fresher-band measurements."""
    fresh_jobs = [
        job for job in data.jobs if job.get("experience_level") == FRESHER_LEVEL
    ]
    skills_by_job = data.skills_by_job
    fresh_counts: Counter[str] = Counter()
    for job in fresh_jobs:
        fresh_counts.update(skills_by_job.get(job["id"], set()))
    role_groups = _group_jobs(data.jobs, "title")
    role_rows = []
    for title, group in role_groups.items():
        fresh_count = sum(job.get("experience_level") == FRESHER_LEVEL for job in group)
        if fresh_count:
            role_rows.append(
                {
                    "name": title,
                    "fresher_pct": _round_number(fresh_count / len(group) * 100),
                    "job_count": len(group),
                }
            )
    role_rows.sort(
        key=lambda row: (-row["fresher_pct"], -row["job_count"], row["name"].casefold())
    )
    return {
        "share_pct": (
            _round_number(len(fresh_jobs) / len(data.jobs) * 100)
            if data.jobs and (data.source != "yubhub" or fresh_jobs)
            else None
        ),
        **_salary_metrics(fresh_jobs),
        "roles": role_rows[:8],
        "skills": [
            {
                "name": name,
                "share_pct": _round_number(count / len(fresh_jobs) * 100),
            }
            for name, count in sorted(
                fresh_counts.items(),
                key=lambda item: (-item[1], item[0].casefold()),
            )[:10]
        ],
    }


def _competition_rows(
    jobs: list[dict[str, Any]],
    field: str,
    limit: int | None = None,
) -> list[dict[str, Any]]:
    """Calculate average applicants per opening for each group."""
    ratios: dict[str, list[float]] = {}
    for job in jobs:
        name = job.get(field)
        applicants = job.get("applicants")
        openings = job.get("openings")
        if (
            isinstance(name, str)
            and name.strip()
            and isinstance(applicants, (int, float))
            and isinstance(openings, (int, float))
            and openings > 0
        ):
            ratios.setdefault(name.strip(), []).append(applicants / openings)
    rows = [
        {"name": name, "ratio": _round_number(sum(values) / len(values))}
        for name, values in ratios.items()
    ]
    rows.sort(key=lambda row: -row["ratio"])
    return rows[:limit] if limit is not None else rows


def _quantile(values: list[float], percentile: float) -> float | None:
    """Return a linear-interpolated one-decimal percentile."""
    if not values:
        return None
    return _round_number(float(np.percentile(values, percentile)))


def _salary_metrics(jobs: list[dict[str, Any]]) -> dict[str, Any]:
    """Summarize salary values by currency and period without converting units."""
    values_by_unit: dict[str, list[float]] = {}
    for job in jobs:
        unit = _salary_unit(job)
        amount = _salary_amount(job)
        if unit is not None and amount is not None:
            values_by_unit.setdefault(unit, []).append(amount)

    salary_stats = {
        unit: {
            "count": len(values),
            "median": _round_number(float(median(values))),
            "p25": _quantile(values, 25),
            "p75": _quantile(values, 75),
        }
        for unit, values in sorted(values_by_unit.items())
    }
    metrics: dict[str, Any] = {
        "salary_stats": salary_stats,
        "median_salary_lpa": None,
        "p25_salary_lpa": None,
        "p75_salary_lpa": None,
        "median_salary_usd": None,
        "p25_salary_usd": None,
        "p75_salary_usd": None,
        "median_salary_usd_hourly": None,
        "p25_salary_usd_hourly": None,
        "p75_salary_usd_hourly": None,
    }

    for unit, prefix in (
        ("INR/LPA", "salary_lpa"),
        ("USD/year", "salary_usd"),
        ("USD/hour", "salary_usd_hourly"),
    ):
        stats = salary_stats.get(unit)
        if stats is not None:
            metrics[f"median_{prefix}"] = stats["median"]
            metrics[f"p25_{prefix}"] = stats["p25"]
            metrics[f"p75_{prefix}"] = stats["p75"]
    return metrics


def _estimator(
    jobs: list[dict[str, Any]],
) -> dict[str, Any]:
    """Build title-level salary ranges and experience-level fallbacks."""
    title_groups = _group_jobs(jobs, "title")
    level_groups = _group_jobs(jobs, "experience_level")
    titles = sorted(title_groups)
    levels = _ordered_levels(level_groups)
    table: dict[str, dict[str, Any]] = {}
    stats_by_title_level: dict[str, dict[str, Any]] = {}
    stats_by_level: dict[str, dict[str, Any]] = {}

    for title in titles:
        for level in levels:
            matching_jobs = [
                job
                for job in title_groups[title]
                if job.get("experience_level") == level
            ]
            salaries = [
                salary
                for job in matching_jobs
                if (salary := _salary_lpa(job)) is not None
            ]
            salary_stats = _salary_metrics(matching_jobs)["salary_stats"]
            key = f"{title}|{level}"
            eligible_stats = {
                unit: stats
                for unit, stats in salary_stats.items()
                if stats["count"] >= 8
            }
            if eligible_stats:
                stats_by_title_level[key] = eligible_stats
            if salaries:
                table[key] = {
                    "count": len(salaries),
                    "median": _round_number(float(median(salaries))),
                    "low": _quantile(salaries, 25),
                    "high": _quantile(salaries, 75),
                }

    fallback: dict[str, dict[str, Any]] = {}
    for level in levels:
        matching_jobs = [
            job for job in jobs if job.get("experience_level") == level
        ]
        salaries = [
            salary
            for job in matching_jobs
            if (salary := _salary_lpa(job)) is not None
        ]
        salary_stats = _salary_metrics(matching_jobs)["salary_stats"]
        if salary_stats:
            stats_by_level[level] = salary_stats
        if salaries:
            fallback[level] = {
                "median": _round_number(float(median(salaries))),
                "low": _quantile(salaries, 25),
                "high": _quantile(salaries, 75),
            }

    return {
        "titles": titles,
        "levels": levels,
        "table": table,
        "level_fallback": fallback,
        "salary_stats": {
            "by_title_level": stats_by_title_level,
            "by_level": stats_by_level,
        },
    }


def build_jobs_reality(
    requested_source: str | None = None,
    requested_country: str | None = None,
) -> dict[str, Any]:
    """Build salary, competition, education, and estimator insights."""
    data = load_insight_data(requested_source, requested_country)
    estimator_data = (
        data
        if data.source == "dataset"
        else load_insight_data("dataset", data.country)
    )
    jobs = data.jobs
    salary_jobs = estimator_data.jobs
    experience_groups = _group_jobs(salary_jobs, "experience_level")
    cities = _salary_groups(
        _group_jobs(salary_jobs, "city", exclude_remote=True),
        sort_by_salary=True,
    )
    roles = _salary_groups(
        _group_jobs(salary_jobs, "title"),
        sort_by_salary=True,
        limit=10,
    )
    education = _salary_groups(_group_jobs(jobs, "education"), sort_by_salary=True)
    note = _compose_note(
        data,
        include_competition=True,
        include_education=True,
        include_fresher=True,
        include_salary_context=True,
    )
    response = {
        "salary_stats": _salary_metrics(salary_jobs)["salary_stats"],
        "experience": [
            {
                "name": name,
                "job_count": len(experience_groups[name]),
                **_salary_metrics(experience_groups[name]),
            }
            for name in _ordered_levels(experience_groups)
        ],
        "cities": cities,
        "roles": roles,
        "skill_premium": _skill_premiums(data),
        "fresher": _fresher_stats(data),
        "competition": {
            "by_company_type": _competition_rows(jobs, "company_type"),
            "by_role": _competition_rows(jobs, "title", limit=8),
        },
        "education": education,
        "salary_source": estimator_data.source,
        "estimator_source": estimator_data.source,
        "estimator": _estimator(estimator_data.jobs),
        "meta": {
            "note": JOBS_DATASET_NOTE if data.source == "dataset" else (note or ""),
        },
    }
    return _with_response_metadata(response, data, note)


def _role_coordinates(
    role_names: list[str],
    skills_by_role: dict[str, Counter[str]],
    role_counts: dict[str, int],
) -> dict[str, tuple[float, float, int]]:
    """Calculate normalized two-dimensional PCA positions and clusters."""
    skill_names = sorted(
        {skill for counts in skills_by_role.values() for skill in counts},
        key=str.casefold,
    )
    if not role_names or not skill_names:
        return {name: (0.0, 0.0, 0) for name in role_names}

    matrix = np.array(
        [
            [
                skills_by_role[name][skill] / role_counts[name]
                for skill in skill_names
            ]
            for name in role_names
        ],
        dtype=float,
    )
    centered = matrix - matrix.mean(axis=0)
    left, singular_values, right = np.linalg.svd(centered, full_matrices=False)
    component_count = min(2, left.shape[1])
    coordinates = np.zeros((len(role_names), 2), dtype=float)
    if component_count:
        coordinates[:, :component_count] = (
            left[:, :component_count] * singular_values[:component_count]
        )
        for component in range(component_count):
            pivot = int(np.argmax(np.abs(right[component])))
            if right[component, pivot] < 0:
                coordinates[:, component] *= -1

    for component in range(2):
        minimum = coordinates[:, component].min()
        maximum = coordinates[:, component].max()
        if maximum > minimum:
            coordinates[:, component] = (
                coordinates[:, component] - minimum
            ) / (maximum - minimum)
        else:
            coordinates[:, component] = 0

    clusters = [0] * len(role_names)
    if len(role_names) >= 5:
        from importlib.util import find_spec

        if find_spec("sklearn") is not None:
            from sklearn.cluster import KMeans

            clusters = KMeans(
                n_clusters=5,
                random_state=42,
                n_init=10,
            ).fit_predict(matrix).tolist()

    return {
        name: (
            _round_number(float(coordinates[index, 0]), 3),
            _round_number(float(coordinates[index, 1]), 3),
            int(clusters[index]),
        )
        for index, name in enumerate(role_names)
    }


def build_careers(
    requested_source: str | None = None,
    requested_country: str | None = None,
) -> dict[str, Any]:
    """Build skill and role-map data from one selected source."""
    data = load_insight_data(requested_source, requested_country)
    role_groups = _group_jobs(data.jobs, "title")
    role_names = sorted(role_groups)
    role_counts = {name: len(group) for name, group in role_groups.items()}
    skills_by_role: dict[str, Counter[str]] = {}
    for name, group in role_groups.items():
        counts: Counter[str] = Counter()
        for job in group:
            counts.update(data.skills_by_job.get(job["id"], set()))
        skills_by_role[name] = counts

    coordinates = _role_coordinates(role_names, skills_by_role, role_counts)
    careers_roles = []
    for name in role_names:
        group = role_groups[name]
        counts = skills_by_role[name]
        top_skills = sorted(
            counts.items(),
            key=lambda item: (-item[1], item[0].casefold()),
        )
        skills = [
            {
                "name": skill,
                "share_pct": _round_number(count / len(group) * 100),
            }
            for skill, count in top_skills
        ]
        x, y, cluster = coordinates[name]
        careers_roles.append(
            {
                "name": name,
                "job_count": len(group),
                **_salary_metrics(group),
                "core_skills": [
                    skill
                    for skill, count in top_skills
                    if count / len(group) >= 0.25
                ][:6],
                "top_skills": skills[:5],
                "x": x,
                "y": y,
                "cluster": cluster,
            }
        )

    note = _compose_note(data)
    response = {
        "skills": [row["name"] for row in _skill_rows(data)],
        "roles": careers_roles,
    }
    return _with_response_metadata(response, data, note)


def get_source_status() -> dict[str, list[dict[str, Any]]]:
    """Return the latest refresh state for each allowed source."""
    with Session(engine) as session:
        latest_runs: dict[str, SourceRun] = {}
        for source in ("dataset", "yubhub"):
            run = session.scalar(
                select(SourceRun)
                .where(SourceRun.source == source)
                .order_by(SourceRun.started_at.desc(), SourceRun.id.desc())
                .limit(1)
            )
            if run is not None:
                latest_runs[source] = run

        job_counts = dict(
            session.execute(
                select(Job.source, func.count(Job.id)).group_by(Job.source)
            ).all()
        )

    sources = []
    for source in ("dataset", "yubhub"):
        run = latest_runs.get(source)
        sources.append(
            {
                "source": source,
                "jobs_count": int(job_counts.get(source, 0)),
                "last_run_at": (
                    _iso_timestamp(run.finished_at or run.started_at)
                    if run is not None
                    else None
                ),
                "jobs_added": run.jobs_added if run is not None else 0,
                "jobs_updated": run.jobs_updated if run is not None else 0,
                "status": run.status if run is not None else "never_run",
                "error_message": run.error_message if run is not None else None,
            }
        )
    return {"sources": sources}
