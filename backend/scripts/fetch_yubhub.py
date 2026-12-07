import argparse

from app.services.yubhub_refresh import YubHubRefreshError, refresh_yubhub


def main() -> None:
    """Refresh YubHub jobs using the configured page limit."""
    parser = argparse.ArgumentParser(description="Fetch jobs from YubHub.")
    parser.add_argument("--page-limit", type=int, default=1)
    arguments = parser.parse_args()

    try:
        result = refresh_yubhub(page_limit=arguments.page_limit)
    except YubHubRefreshError as error:
        raise SystemExit(f"YubHub refresh failed: {error}") from error

    print(f"YubHub run: {result['run_id']}")
    print(f"Jobs fetched: {result['jobs_fetched']}")
    print(f"Jobs added: {result['jobs_added']}; jobs updated: {result['jobs_updated']}")


if __name__ == "__main__":
    main()
