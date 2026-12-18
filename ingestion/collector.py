import logging
import requests
from sqlalchemy.exc import SQLAlchemyError

from ingestion.github import fetch_github_repositories
from ingestion.huggingface import fetch_huggingface_models
from ingestion.stackexchange import fetch_stackexchange_questions

from database.storage import (
    get_enabled_sources,
    start_collection,
    save_collection,
    fail_collection
)

logger = logging.getLogger(__name__)


def collect_configured_sources(limit=5):
    providers = {
        "github": fetch_github_repositories,
        "huggingface": fetch_huggingface_models,
        "stackexchange": fetch_stackexchange_questions
    }

    sources = get_enabled_sources()

    results = {
        "sources": len(sources),
        "successful": 0,
        "failed": 0,
        "records_saved": 0
    }

    for source in sources:
        provider = source["provider"]
        source_key = source["source_key"]

        run_id = start_collection(source)

        logger.info(
            "Collecting %s source: %s",
            provider,
            source_key
        )

        try:
            records = providers[provider](source_key, limit)

            # Only public GitHub repositories and HF models are shared.
            if provider in ("github", "huggingface"):
                records = [
                    record for record in records
                    if record.get("private") is False
                ]

            saved_count = save_collection(
                source, run_id, records
            )

            results["successful"] += 1
            results["records_saved"] += saved_count

            logger.info(
                "Saved %s records from %s",
                saved_count,
                provider
            )

        except (
            requests.exceptions.RequestException,
            ValueError,
            SQLAlchemyError
        ) as error:

            error_type = type(error).__name__

            fail_collection(run_id, error_type)

            results["failed"] += 1

            logger.error(
                "Collection failed for %s: %s",
                provider,
                error_type
            )

    return results


if __name__ == "__main__":
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)s | %(message)s"
    )

    results = collect_configured_sources()

    for key, value in results.items():
        print(f"{key}: {value}")

    if results["failed"]:
        raise SystemExit(1)