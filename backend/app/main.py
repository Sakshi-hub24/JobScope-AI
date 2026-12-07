from typing import Literal

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware

from app.db import check_db
from app.services.insights import (
    build_careers,
    build_jobs_reality,
    build_market,
    get_source_status,
)
from app.services.yubhub_refresh import YubHubRefreshError, refresh_yubhub

app = FastAPI(title="JobScope API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/health/db")
def health_db():
    return {"database": "connected" if check_db() else "error"}


@app.post("/api/admin/refresh/yubhub")
def refresh_yubhub_endpoint(page_limit: int = Query(default=1, ge=1)):
    """Refresh YubHub jobs and report source API failures as HTTP 502."""
    try:
        return refresh_yubhub(page_limit=page_limit)
    except YubHubRefreshError as error:
        raise HTTPException(status_code=502, detail=str(error)) from error


@app.get("/api/market")
def market_endpoint(
    source: Literal["dataset", "yubhub"] | None = None,
    country: str | None = None,
):
    """Return market metrics for one source and country."""
    return build_market(source, country)


@app.get("/api/jobs-reality")
def jobs_reality_endpoint(
    source: Literal["dataset", "yubhub"] | None = None,
    country: str | None = None,
):
    """Return jobs-reality metrics for one source and country."""
    return build_jobs_reality(source, country)


@app.get("/api/careers")
def careers_endpoint(
    source: Literal["dataset", "yubhub"] | None = None,
    country: str | None = None,
):
    """Return career data for one source and country."""
    return build_careers(source, country)


@app.get("/api/sources")
def sources_endpoint():
    """Return the latest source run and row counts for both allowed sources."""
    return get_source_status()