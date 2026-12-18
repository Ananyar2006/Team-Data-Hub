import logging

from ingestion.collector import collect_configured_sources
from processing.pipeline import process_pending_records


def main():
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(message)s"
    )

    logging.info("Starting data collection")

    collection = collect_configured_sources(limit=5)

    logging.info("Collection results: %s", collection)

    processing = process_pending_records(limit=100)

    logging.info("Processing results: %s", processing)

    if collection["failed"] or processing["failed"]:
        logging.warning("Pipeline completed with failures")
        return 1

    logging.info("Pipeline completed successfully")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())