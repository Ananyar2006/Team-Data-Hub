import json
from sqlalchemy import text
from database.connection import get_engine

def get_enabled_sources():
    with get_engine().connect() as connection:
        result = connection.execute(text("""
            SELECT id, team_id, provider, source_key
            FROM monitored_sources
            WHERE enabled = true
            ORDER BY provider, source_key
        """))

        return [dict(row) for row in result.mappings()]


def start_collection(source):
    with get_engine().begin() as connection:
        return connection.execute(
            text("""
                INSERT INTO collection_runs (
                    monitored_source_id, team_id, status
                )
                VALUES (:source_id, :team_id, 'running')
                RETURNING id
            """),
            {
                "source_id": source["id"],
                "team_id": source["team_id"]
            }
        ).scalar_one()


def get_record_id(provider, record):
    identity_fields = {
        "github": "id",
        "huggingface": "id",
        "stackexchange": "question_id"
    }

    value = record.get(identity_fields[provider])

    if value is None or not str(value).strip():
        raise ValueError("Missing provider record ID")

    record_id = str(value).strip()

    if len(record_id) > 200:
        raise ValueError("Provider record ID is too long")

    return record_id


def save_collection(source, run_id, records):
    saved_count = 0

    # Raw records and processing placeholders are saved together.
    with get_engine().begin() as connection:

        for record in records:
            record_id = get_record_id(
                source["provider"], record
            )

            raw_id = connection.execute(
                text("""
                    INSERT INTO raw_records (
                        collection_run_id,
                        monitored_source_id,
                        team_id,
                        provider_record_id,
                        payload
                    )
                    VALUES (
                        :run_id,
                        :source_id,
                        :team_id,
                        :record_id,
                        CAST(:payload AS jsonb)
                    )
                    ON CONFLICT (
                        collection_run_id,
                        provider_record_id
                    )
                    DO NOTHING
                    RETURNING id
                """),
                {
                    "run_id": run_id,
                    "source_id": source["id"],
                    "team_id": source["team_id"],
                    "record_id": record_id,
                    "payload": json.dumps(record)
                }
            ).scalar_one_or_none()

            if raw_id is None:
                continue

            connection.execute(
                text("""
                    INSERT INTO processed_records (
                        raw_record_id,
                        collection_run_id,
                        team_id,
                        status
                    )
                    VALUES (
                        :raw_id,
                        :run_id,
                        :team_id,
                        'pending'
                    )
                """),
                {
                    "raw_id": raw_id,
                    "run_id": run_id,
                    "team_id": source["team_id"]
                }
            )

            saved_count += 1

        connection.execute(
            text("""
                UPDATE collection_runs
                SET status = 'success',
                    finished_at = now(),
                    updated_at = now()
                WHERE id = :run_id
            """),
            {"run_id": run_id}
        )

    return saved_count


def fail_collection(run_id, error_type):
    with get_engine().begin() as connection:
        connection.execute(
            text("""
                UPDATE collection_runs
                SET status = 'failed',
                    error_type = :error_type,
                    finished_at = now(),
                    updated_at = now()
                WHERE id = :run_id
            """),
            {
                "run_id": run_id,
                "error_type": error_type
            }
        )