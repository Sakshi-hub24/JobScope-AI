import time
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation
from typing import Any
from urllib.parse import quote

import httpx

from app.country import infer_country, normalize_country_name
from app.sources.base import BaseAdapter

BASE_URL = "https://api.yubhub.co"
USER_AGENT = "JobScope-student-project"
MIN_REQUEST_INTERVAL_SECONDS = 2.5
MAX_RETRIES = 3
PER_PAGE = 30


class YubHubAPIError(RuntimeError):
    """Raised when YubHub returns an unusable response."""


class YubHubAdapter(BaseAdapter):
    """Fetch and normalize public YubHub job records."""

    def __init__(self, query: str = "India", page_limit: int = 1) -> None:
        if len(query.strip()) < 2:
            raise ValueError("YubHub search query must contain at least two characters.")
        if page_limit < 1:
            raise ValueError("YubHub page limit must be at least one.")

        self.query = query.strip()
        self.page_limit = page_limit
        self.client = httpx.Client(
            timeout=30.0,
            headers={"User-Agent": USER_AGENT},
        )
        self._last_request_started: float | None = None

    def close(self) -> None:
        """Close the HTTP client."""
        self.client.close()

    def fetch(self) -> list[dict[str, Any]]:
        """Fetch search pages and their documented detail records."""
        jobs: list[dict[str, Any]] = []
        seen_ids: set[str] = set()

        for page in range(1, self.page_limit + 1):
            search_response = self._get_json(
                "/search",
                params={"q": self.query, "page": page, "perPage": PER_PAGE},
            )
            search_data = self._data_object(search_response, "search")
            summaries = search_data.get("jobs")
            if not isinstance(summaries, list):
                raise YubHubAPIError("YubHub search response has no jobs list.")

            for summary in summaries:
                if not isinstance(summary, dict):
                    raise YubHubAPIError("YubHub search returned an invalid job.")
                job_id = summary.get("id")
                if not isinstance(job_id, str) or not job_id:
                    raise YubHubAPIError("A YubHub search result has no job id.")
                if job_id in seen_ids:
                    continue
                seen_ids.add(job_id)

                detail_response = self._get_json(
                    f"/stats/job/{quote(job_id, safe='')}"
                )
                detail = self._data_object(detail_response, "job detail")
                jobs.append(detail)

            total_pages = search_data.get("totalPages")
            if not summaries or (
                isinstance(total_pages, int) and page >= total_pages
            ):
                break

        return jobs

    def normalize(self, raw: dict[str, Any]) -> dict[str, Any]:
        """Map one observed YubHub detail record to the shared job shape."""
        job_id = self._optional_text(raw, "id")
        if job_id is None:
            raise YubHubAPIError("A YubHub job detail has no id.")

        skill_data = raw.get("skills") or {}
        if not isinstance(skill_data, dict):
            raise YubHubAPIError(f"YubHub job {job_id} has invalid skills data.")
        provided_skills: list[str] = []
        for skill_type in ("required", "preferred"):
            values = skill_data.get(skill_type, [])
            if not isinstance(values, list):
                raise YubHubAPIError(
                    f"YubHub job {job_id} has invalid {skill_type} skills."
                )
            for value in values:
                if not isinstance(value, str):
                    raise YubHubAPIError(
                        f"YubHub job {job_id} has a non-text skill."
                    )
                skill_name = value.strip()
                if skill_name:
                    provided_skills.append(skill_name)

        city = self._optional_text(raw, "city_display")
        if city is None:
            city = self._optional_text(raw, "address_locality")
        country_value = self._optional_text(raw, "country")
        country = (
            normalize_country_name(country_value)
            if country_value is not None
            else infer_country(self._optional_text(raw, "location") or city)
        )

        return {
            "source": "yubhub",
            "source_job_id": job_id,
            "country": country,
            "title": self._optional_text(raw, "title"),
            "company": self._optional_text(raw, "company"),
            "city": city,
            "work_mode": self._optional_text(raw, "work_arrangement"),
            "experience_level": self._optional_text(raw, "experience_level"),
            "education": None,
            "company_type": None,
            "industry": self._optional_text(raw, "industry"),
            "salary_min": self._optional_decimal(raw, "salary_min"),
            "salary_max": self._optional_decimal(raw, "salary_max"),
            "salary_currency": self._optional_text(raw, "salary_currency"),
            "salary_period": self._optional_text(raw, "salary_period"),
            "description": self._optional_text(raw, "description"),
            "posted_at": self._posted_at(raw.get("posted_at"), job_id),
            "applicants": None,
            "openings": None,
            "url": self._optional_text(raw, "source_url"),
            "provided_skills": provided_skills,
        }

    def _get_json(
        self,
        path: str,
        params: dict[str, str | int] | None = None,
    ) -> dict[str, Any]:
        """Request JSON with rate spacing and retries for 429 or server errors."""
        for retry_number in range(MAX_RETRIES + 1):
            self._wait_for_request_slot()
            response = self.client.get(f"{BASE_URL}{path}", params=params)

            if response.status_code == 429 or response.status_code >= 500:
                if retry_number == MAX_RETRIES:
                    response.raise_for_status()
                retry_after = self._retry_after_seconds(response)
                backoff = 2**retry_number
                time.sleep(
                    max(MIN_REQUEST_INTERVAL_SECONDS, retry_after, backoff)
                )
                continue

            response.raise_for_status()
            try:
                body = response.json()
            except ValueError as error:
                raise YubHubAPIError("YubHub returned invalid JSON.") from error
            if not isinstance(body, dict):
                raise YubHubAPIError("YubHub returned an unexpected JSON shape.")
            return body

        raise YubHubAPIError("YubHub request retries were exhausted.")

    def _wait_for_request_slot(self) -> None:
        """Keep at least 2.5 seconds between outgoing requests."""
        if self._last_request_started is not None:
            elapsed = time.monotonic() - self._last_request_started
            remaining = MIN_REQUEST_INTERVAL_SECONDS - elapsed
            if remaining > 0:
                time.sleep(remaining)
        self._last_request_started = time.monotonic()

    @staticmethod
    def _retry_after_seconds(response: httpx.Response) -> float:
        """Read a numeric Retry-After value when YubHub supplies one."""
        value = response.headers.get("Retry-After")
        if value is None:
            return 0.0
        try:
            return max(0.0, float(value))
        except ValueError:
            return 0.0

    @staticmethod
    def _data_object(body: dict[str, Any], response_name: str) -> dict[str, Any]:
        """Return the documented data object from an API response."""
        data = body.get("data")
        if not isinstance(data, dict):
            raise YubHubAPIError(
                f"YubHub {response_name} response has no data object."
            )
        return data

    @staticmethod
    def _optional_text(raw: dict[str, Any], field: str) -> str | None:
        """Read an optional text value without coercing other data types."""
        value = raw.get(field)
        if value is None:
            return None
        if not isinstance(value, str):
            raise YubHubAPIError(f"YubHub field {field} is not text.")
        value = value.strip()
        return value or None

    @classmethod
    def _optional_decimal(cls, raw: dict[str, Any], field: str) -> Decimal | None:
        """Read an optional numeric salary without changing its currency."""
        value = raw.get(field)
        if value is None:
            return None
        try:
            amount = Decimal(str(value))
        except InvalidOperation as error:
            raise YubHubAPIError(
                f"YubHub field {field} is not a valid number."
            ) from error
        if not amount.is_finite():
            raise YubHubAPIError(f"YubHub field {field} is not a finite number.")
        return amount

    @staticmethod
    def _posted_at(value: Any, job_id: str) -> datetime | None:
        """Convert the observed epoch-millisecond date to UTC datetime."""
        if value is None:
            return None
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            raise YubHubAPIError(f"YubHub job {job_id} has an invalid posted_at.")
        try:
            return datetime.fromtimestamp(
                value / 1000,
                tz=timezone.utc,
            ).replace(tzinfo=None)
        except (OverflowError, OSError, ValueError) as error:
            raise YubHubAPIError(
                f"YubHub job {job_id} has an invalid posted_at."
            ) from error
