import os
import uuid

import pytest
from sqlalchemy import text

from database.connection import get_engine
from database.storage import (
    start_collection,
    save_collection,
    fail_collection
)
from database.queries import (
    get_dashboard_records,
    get_source_summary,
    get_collection_history
)
from processing.pipeline import save_processed_record
from processing.transform import transform_record


pytestmark = [
    pytest.mark.postgresql,
    pytest.mark.skipif(
        os.environ.get("TDH_SHELL_DATABASE_URL_PRESENT") != "1",
        reason="Test database URL is not configured"
    )
]

@pytest.fixture
def test_source():
    engine = get_engine()

    # Prevent accidental writes to the application database.
    with engine.connect() as connection:
        database = connection.execute(
            text("SELECT current_database()")
        ).scalar_one()

    if database != "team_data_hub_test":
        pytest.fail("Integration tests require team_data_hub_test")

    suffix = uuid.uuid4().hex[:10]

    with engine.begin() as connection:
        organisation_id = connection.execute(
            text("""
                INSERT INTO organisations (name)
                VALUES (:name)
                RETURNING id
            """),
            {"name": f"Test Organisation {suffix}"}
        ).scalar_one()

        team_id = connection.execute(
            text("""
                INSERT INTO teams (organisation_id, name)
                VALUES (:org, :name)
                RETURNING id
            """),
            {
                "org": organisation_id,
                "name": f"Test Team {suffix}"
            }
        ).scalar_one()

        user_id = connection.execute(
            text("""
                INSERT INTO users (email, display_name)
                VALUES (:email, 'Test Member')
                RETURNING id
            """),
            {"email": f"test-{suffix}@example.com"}
        ).scalar_one()

        connection.execute(
            text("""
                INSERT INTO team_memberships (
                    user_id, team_id, role
                )
                VALUES (:user, :team, 'member')
            """),
            {"user": user_id, "team": team_id}
        )

        source_id = connection.execute(
            text("""
                INSERT INTO monitored_sources (
                    team_id, provider, source_key
                )
                VALUES (:team, 'github', 'pytorch')
                RETURNING id
            """),
            {"team": team_id}
        ).scalar_one()

    source = {
        "id": source_id,
        "team_id": team_id,
        "user_id": user_id,
        "provider": "github",
        "source_key": "pytorch"
    }

    try:
        yield source

    finally:
        with engine.begin() as connection:
            # Delete dependent records before their parent records.
            for table in (
                "processed_records",
                "raw_records",
                "collection_runs",
                "monitored_sources"
            ):
                connection.execute(
                    text(f"""
                        DELETE FROM {table}
                        WHERE team_id = :team
                    """),
                    {"team": team_id}
                )

            connection.execute(
                text("""
                    DELETE FROM team_memberships
                    WHERE user_id = :user
                      AND team_id = :team
                """),
                {"user": user_id, "team": team_id}
            )

            connection.execute(
                text("DELETE FROM users WHERE id = :id"),
                {"id": user_id}
            )

            connection.execute(
                text("DELETE FROM teams WHERE id = :id"),
                {"id": team_id}
            )

            connection.execute(
                text("DELETE FROM organisations WHERE id = :id"),
                {"id": organisation_id}
            )

def sample_record():
    return {
        "id": 1001,
        "full_name": "example/project",
        "private": False,
        "stargazers_count": 100
    }


def test_raw_storage(test_source):
    run_id = start_collection(test_source)

    count = save_collection(
        test_source, run_id, [sample_record()]
    )

    assert count == 1

    with get_engine().connect() as connection:
        payload = connection.execute(
            text("""
                SELECT payload FROM raw_records
                WHERE collection_run_id = :run
            """),
            {"run": run_id}
        ).scalar_one()

    assert payload == sample_record()


def test_duplicate_prevention(test_source):
    run_id = start_collection(test_source)

    record = sample_record()

    count = save_collection(
        test_source, run_id, [record, record]
    )

    assert count == 1


def test_failed_collection_history(test_source):
    run_id = start_collection(test_source)

    fail_collection(run_id, "Timeout")

    history = get_collection_history(
        test_source["user_id"],
        test_source["team_id"]
    )

    assert len(history) == 1
    assert history.iloc[0]["status"] == "failed"
    assert history.iloc[0]["error_type"] == "Timeout"


def test_source_summary(test_source):
    summary = get_source_summary(
        test_source["user_id"],
        test_source["team_id"]
    )

    assert len(summary) == 1
    assert summary.iloc[0]["provider"] == "github"
    assert summary.iloc[0]["total"] == 1


def test_processed_dashboard_record(test_source):
    run_id = start_collection(test_source)
    record = sample_record()

    save_collection(test_source, run_id, [record])

    with get_engine().connect() as connection:
        processed_id = connection.execute(
            text("""
                SELECT id FROM processed_records
                WHERE collection_run_id = :run
            """),
            {"run": run_id}
        ).scalar_one()

    summary = transform_record("github", record)

    save_processed_record(processed_id, summary)

    records = get_dashboard_records(
        test_source["user_id"],
        test_source["team_id"]
    )

    assert len(records) == 1

    result = records.iloc[0]["summary"]

    assert result["title"] == "example/project"
    assert result["metrics"]["stars"] == 100


def test_pending_records_not_displayed(test_source):
    run_id = start_collection(test_source)

    save_collection(
        test_source, run_id, [sample_record()]
    )

    records = get_dashboard_records(
        test_source["user_id"],
        test_source["team_id"]
    )

    assert records.empty