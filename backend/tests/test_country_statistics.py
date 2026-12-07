import importlib
import sys
import types
from datetime import datetime
from decimal import Decimal

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.models import Base, Job


@pytest.fixture
def market_builder(monkeypatch):
    engine = create_engine("sqlite://")
    database_stub = types.ModuleType("app.db")
    database_stub.engine = engine
    monkeypatch.setitem(sys.modules, "app.db", database_stub)
    sys.modules.pop("app.services.insights", None)
    insights = importlib.import_module("app.services.insights")

    Base.metadata.create_all(engine)
    with Session(engine) as session:
        session.add_all(
            [
                Job(
                    source="dataset",
                    source_job_id="india-job",
                    country="India",
                    title="Data Analyst",
                    city="Bengaluru",
                    work_mode="Remote",
                    posted_at=datetime(2026, 1, 1),
                    salary_min=Decimal("2.00"),
                    salary_max=Decimal("4.00"),
                    salary_currency="USD",
                    salary_period="hour",
                ),
                Job(
                    source="dataset",
                    source_job_id="us-job",
                    country="United States",
                    title="Data Analyst",
                    city="Seattle",
                    work_mode="Onsite",
                    posted_at=datetime(2026, 1, 2),
                    salary_min=Decimal("80000.00"),
                    salary_max=Decimal("100000.00"),
                    salary_currency="USD",
                    salary_period="year",
                ),
            ]
        )
        session.commit()

    yield insights, engine

    engine.dispose()
    sys.modules.pop("app.services.insights", None)


def test_market_statistics_filter_country_or_include_all(market_builder):
    insights, _engine = market_builder
    india = insights.build_market(
        requested_source="dataset",
        requested_country="India",
    )
    all_countries = insights.build_market(
        requested_source="dataset",
        requested_country="all",
    )

    assert india["country"] == "India"
    assert india["stats"]["postings"] == 1
    assert india["stats"]["remote_share_pct"] == 100
    assert [item["name"] for item in india["work_mode"]] == ["Remote"]
    assert india["stats"]["salary_stats"] == {
        "USD/hour": {"count": 1, "median": 3.0, "p25": 3.0, "p75": 3.0}
    }

    assert all_countries["country"] == "all"
    assert all_countries["stats"]["postings"] == 2
    assert all_countries["stats"]["remote_share_pct"] == 50
    assert {item["name"] for item in all_countries["work_mode"]} == {
        "Remote",
        "Onsite",
    }
    assert all_countries["stats"]["salary_stats"] == {
        "USD/hour": {"count": 1, "median": 3.0, "p25": 3.0, "p75": 3.0},
        "USD/year": {
            "count": 1,
            "median": 90000.0,
            "p25": 90000.0,
            "p75": 90000.0,
        },
    }
    assert "Mixes countries, so treat as a rough guide." in all_countries["note"]


def test_jobs_reality_exposes_available_salary_ranges_by_unit(market_builder):
    insights, _engine = market_builder
    india = insights.build_jobs_reality(
        requested_source="dataset",
        requested_country="India",
    )

    assert india["salary_stats"] == {
        "USD/hour": {"count": 1, "median": 3.0, "p25": 3.0, "p75": 3.0}
    }


def test_yubhub_jobs_reality_uses_country_filtered_kaggle_estimator(
    market_builder,
):
    insights, engine = market_builder
    with Session(engine) as session:
        session.add(
            Job(
                source="yubhub",
                source_job_id="live-india-job",
                country="India",
                title="Live Data Analyst",
                experience_level="Senior",
                salary_min=Decimal("3.00"),
                salary_max=Decimal("5.00"),
                salary_currency="USD",
                salary_period="hour",
            )
        )
        session.add_all(
            [
                Job(
                    source="dataset",
                    source_job_id=f"estimator-india-{index}",
                    country="India",
                    title="Data Analyst",
                    experience_level="Senior",
                    salary_min=Decimal("5.00"),
                    salary_max=Decimal("7.00"),
                    salary_currency="INR",
                    salary_period="LPA",
                )
                for index in range(8)
            ]
        )
        session.commit()

    india = insights.build_jobs_reality(
        requested_source="yubhub",
        requested_country="India",
    )
    united_states = insights.build_jobs_reality(
        requested_source="yubhub",
        requested_country="United States",
    )

    assert india["source"] == "yubhub"
    assert india["estimator_source"] == "dataset"
    assert india["estimator"]["table"]["Data Analyst|Senior"]["count"] == 8
    assert united_states["country"] == "United States"
    assert united_states["estimator"]["table"] == {}


def test_yubhub_jobs_reality_uses_country_filtered_kaggle_salary_medians(
    market_builder,
):
    insights, engine = market_builder
    with Session(engine) as session:
        session.add(
            Job(
                source="yubhub",
                source_job_id="live-india-salary-job",
                country="India",
                title="Live Data Analyst",
                city="Mumbai",
                experience_level="Senior",
                salary_min=Decimal("3.00"),
                salary_max=Decimal("5.00"),
                salary_currency="USD",
                salary_period="hour",
            )
        )
        session.add_all(
            [
                Job(
                    source="dataset",
                    source_job_id=f"salary-india-{index}",
                    country="India",
                    title="Data Analyst",
                    city="Bengaluru",
                    experience_level="Fresher (0-1 yr)",
                    salary_min=minimum,
                    salary_max=maximum,
                    salary_currency="INR",
                    salary_period="LPA",
                )
                for index, (minimum, maximum) in enumerate(
                    [
                        (Decimal("4.00"), Decimal("6.00")),
                        (Decimal("6.00"), Decimal("10.00")),
                    ]
                )
            ]
        )
        session.commit()

    india = insights.build_jobs_reality(
        requested_source="yubhub",
        requested_country="India",
    )

    fresher_pay = next(
        row for row in india["experience"] if row["name"] == "Fresher (0-1 yr)"
    )
    bengaluru_pay = next(
        row for row in india["cities"] if row["name"] == "Bengaluru"
    )
    data_analyst_pay = next(
        row for row in india["roles"] if row["name"] == "Data Analyst"
    )

    assert india["source"] == "yubhub"
    assert india["salary_source"] == "dataset"
    assert "Salary medians on this page use Kaggle data for India." in india["note"]
    assert fresher_pay["median_salary_lpa"] == 6.5
    assert fresher_pay["job_count"] == 2
    assert bengaluru_pay["median_salary_lpa"] == 6.5
    assert data_analyst_pay["median_salary_lpa"] == 6.5
