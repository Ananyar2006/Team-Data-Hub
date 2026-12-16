import logging
from datetime import datetime, timezone

import requests

from ingestion.github import fetch_github_repositories
from ingestion.huggingface import fetch_huggingface_models
from ingestion.stackexchange import fetch_stackexchange_questions

logger = logging.getLogger(__name__)


def collect_all(
    github_owner: str,
    model_search: str,
    question_tag: str,
    limit: int = 10
) -> dict:
    """Collect data independently from all three providers."""

    providers = {
        "github": (fetch_github_repositories, github_owner),
        "huggingface": (fetch_huggingface_models, model_search),
        "stackexchange": (fetch_stackexchange_questions, question_tag)
    }

    results = {}

    for provider, (fetch_function, query) in providers.items():

        logger.info("Starting collection from %s", provider)

        try:
            records = fetch_function(query, limit)

            results[provider] = {
                "status": "success",
                "query": query,
                "collected_at": datetime.now(timezone.utc).isoformat(),
                "records": records,
                "count": len(records)
            }

            logger.info(
                "Collected %s records from %s",
                len(records),
                provider
            )

        except (requests.exceptions.RequestException, ValueError) as error:

            # Avoid logging request URLs that may contain credentials.
            error_type = type(error).__name__

            results[provider] = {
                "status": "failed",
                "query": query,
                "attempted_at": datetime.now(timezone.utc).isoformat(),
                "records": [],
                "count": 0,
                "error": error_type
            }

            logger.error(
                "Collection failed for %s: %s",
                provider,
                error_type
            )

    return results


if __name__ == "__main__":

    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)s | %(name)s | %(message)s"
    )

    results = collect_all(
        github_owner="pytorch",
        model_search="bert",
        question_tag="pytorch",
        limit=5
    )

    for provider, result in results.items():
        print(
            f"{provider}: {result['status']} "
            f"({result['count']} records)"
        )
