import json
import logging

from sqlalchemy import text

from database.connection import get_engine
from processing.transform import transform_record

logger = logging.getLogger(__name__)

def get_pending_records(limit=100):
    with get_engine().connect() as connection:
        result = connection.execute(
            text("""
                SELECT
                    pr.id,
                    rr.payload,
                    ms.provider
                FROM processed_records pr
                JOIN raw_records rr
                    ON pr.raw_record_id = rr.id
                JOIN monitored_sources ms
                    ON rr.monitored_source_id = ms.id
                WHERE pr.status = 'pending'
                ORDER BY rr.collected_at, pr.id
                LIMIT :limit
            """),
            {"limit": limit}
        )

        return [dict(row) for row in result.mappings()]


def save_processed_record(record_id, summary):
    with get_engine().begin() as connection:
        connection.execute(
            text("""
                UPDATE processed_records
                SET status = 'processed',
                    summary = CAST(:summary AS jsonb),
                    processed_at = now(),
                    updated_at = now()
                WHERE id = :record_id
                  AND status = 'pending'
            """),
            {
                "record_id": record_id,
                "summary": json.dumps(summary)
            }
        )


def mark_processing_failed(record_id):
    with get_engine().begin() as connection:
        connection.execute(
            text("""
                UPDATE processed_records
                SET status = 'failed',
                    processed_at = now(),
                    updated_at = now()
                WHERE id = :record_id
                  AND status = 'pending'
            """),
            {"record_id": record_id}
        )


def process_pending_records(limit=100):
    records = get_pending_records(limit)

    results = {
        "total": len(records),
        "processed": 0,
        "failed": 0
    }

    for record in records:
        try:
            summary = transform_record(
                record["provider"],
                record["payload"]
            )

        except (ValueError, TypeError, OverflowError, OSError) as error:
            mark_processing_failed(record["id"])

            results["failed"] += 1

            logger.error(
                "Processing failed for record %s: %s",
                record["id"],
                type(error).__name__
            )

            continue

        save_processed_record(record["id"], summary)

        results["processed"] += 1

    return results


if __name__ == "__main__":
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)s | %(message)s"
    )

    results = process_pending_records()

    for key, value in results.items():
        print(f"{key}: {value}")

    if results["failed"]:
        raise SystemExit(1)