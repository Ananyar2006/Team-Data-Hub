"""PostgreSQL constraint tests.

Skipped unless DATABASE_URL was already set in the shell before pytest
imported the Day 1 collectors. Those collectors load .env, and this file
does not. Each test rolls back, so seed data is left unchanged.
"""

import os
import uuid

import pytest
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError, SQLAlchemyError

from database.connection import dispose_engine, get_engine


pytestmark = [
    pytest.mark.postgresql,
    pytest.mark.skipif(
        os.environ.get("TDH_SHELL_DATABASE_URL_PRESENT") != "1",
        reason=(
            "DATABASE_URL is not set in the shell. "
            "PostgreSQL constraint tests are skipped so .env is not read."
        ),
    ),
]


@pytest.fixture(scope="module")
def postgres_engine():
    connection_failed = False
    ready = None

    try:
        engine = get_engine()

        with engine.connect() as connection:
            ready = connection.execute(
                text("SELECT to_regclass('public.user_watchlists')")
            ).scalar()
    except SQLAlchemyError:
        connection_failed = True

    if connection_failed:
        dispose_engine()
        pytest.fail(
            "PostgreSQL connection failed. "
            "Details withheld so DATABASE_URL is not logged.",
            pytrace=False,
        )

    if ready is None:
        dispose_engine()
        pytest.skip(
            "database/schema.sql has not been applied; "
            "PostgreSQL constraint tests skipped"
        )

    yield engine
    dispose_engine()


@pytest.fixture
def db(postgres_engine):
    connection = postgres_engine.connect()
    transaction = connection.begin()

    try:
        yield connection
    finally:
        transaction.rollback()
        connection.close()


def _suffix():
    return uuid.uuid4().hex[:10]


def _organisation(db):
    return db.execute(
        text(
            """
            INSERT INTO organisations (name)
            VALUES (:name)
            RETURNING id
            """
        ),
        {"name": f"ZZ Test {_suffix()}"},
    ).scalar_one()


def _team(db, organisation_id):
    return db.execute(
        text(
            """
            INSERT INTO teams (organisation_id, name)
            VALUES (:organisation_id, :name)
            RETURNING id
            """
        ),
        {
            "organisation_id": organisation_id,
            "name": f"ZZ Team {_suffix()}",
        },
    ).scalar_one()


def _user(db, is_application_admin=False):
    return db.execute(
        text(
            """
            INSERT INTO users (email, display_name, is_application_admin)
            VALUES (:email, :display_name, :is_application_admin)
            RETURNING id
            """
        ),
        {
            "email": f"zz-{_suffix()}@example.com",
            "display_name": "ZZ Tester",
            "is_application_admin": is_application_admin,
        },
    ).scalar_one()


def _membership(db, user_id, team_id, role):
    db.execute(
        text(
            """
            INSERT INTO team_memberships (user_id, team_id, role)
            VALUES (:user_id, :team_id, :role)
            """
        ),
        {"user_id": user_id, "team_id": team_id, "role": role},
    )


def _source(db, team_id, provider, source_key):
    return db.execute(
        text(
            """
            INSERT INTO monitored_sources (team_id, provider, source_key)
            VALUES (:team_id, :provider, :source_key)
            RETURNING id
            """
        ),
        {
            "team_id": team_id,
            "provider": provider,
            "source_key": source_key,
        },
    ).scalar_one()


def _run(db, source_id, team_id, status="success"):
    return db.execute(
        text(
            """
            INSERT INTO collection_runs (
                monitored_source_id,
                team_id,
                status,
                started_at,
                finished_at,
                error_type
            )
            VALUES (
                :source_id,
                :team_id,
                :status,
                now(),
                CASE WHEN :status = 'running' THEN NULL ELSE now() END,
                CASE WHEN :status = 'failed' THEN 'Timeout' ELSE NULL END
            )
            RETURNING id
            """
        ),
        {"source_id": source_id, "team_id": team_id, "status": status},
    ).scalar_one()


def _raw(db, run_id, source_id, team_id, provider_record_id, payload=None):
    return db.execute(
        text(
            """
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
                :provider_record_id,
                CAST(:payload AS jsonb)
            )
            RETURNING id
            """
        ),
        {
            "run_id": run_id,
            "source_id": source_id,
            "team_id": team_id,
            "provider_record_id": provider_record_id,
            "payload": payload or '{"id": 1001, "name": "zz-demo"}',
        },
    ).scalar_one()


def _watch(db, user_id, source_id, team_id):
    db.execute(
        text(
            """
            INSERT INTO user_watchlists (user_id, monitored_source_id, team_id)
            VALUES (:user_id, :source_id, :team_id)
            """
        ),
        {
            "user_id": user_id,
            "source_id": source_id,
            "team_id": team_id,
        },
    )


def test_known_providers_are_accepted(db):
    organisation_id = _organisation(db)
    team_id = _team(db, organisation_id)

    _source(db, team_id, "github", "pytorch")
    _source(db, team_id, "huggingface", "bert")
    _source(db, team_id, "stackexchange", "pytorch")


def test_duplicate_source_configuration_is_rejected(db):
    organisation_id = _organisation(db)
    team_id = _team(db, organisation_id)
    _source(db, team_id, "github", "pytorch")

    with pytest.raises(IntegrityError):
        with db.begin_nested():
            _source(db, team_id, "github", "pytorch")


def test_same_source_key_is_allowed_on_another_team(db):
    organisation_id = _organisation(db)
    team_a = _team(db, organisation_id)
    team_b = _team(db, organisation_id)

    first = _source(db, team_a, "github", "pytorch")
    second = _source(db, team_b, "github", "pytorch")

    assert first != second


def test_unknown_provider_is_rejected(db):
    organisation_id = _organisation(db)
    team_id = _team(db, organisation_id)

    with pytest.raises(IntegrityError):
        with db.begin_nested():
            _source(db, team_id, "gitlab", "pytorch")


def test_invalid_github_source_key_is_rejected(db):
    organisation_id = _organisation(db)
    team_id = _team(db, organisation_id)

    with pytest.raises(IntegrityError):
        with db.begin_nested():
            _source(db, team_id, "github", "not/valid")


def test_team_role_allows_manager_and_member_only(db):
    organisation_id = _organisation(db)
    team_id = _team(db, organisation_id)
    user_id = _user(db, is_application_admin=False)

    for role in ("admin", "owner", "manager "):
        with pytest.raises(IntegrityError):
            with db.begin_nested():
                _membership(db, user_id, team_id, role)

    _membership(db, user_id, team_id, "manager")

    admin_id = _user(db, is_application_admin=True)
    _membership(db, admin_id, team_id, "member")


def test_duplicate_raw_record_within_a_run_is_rejected(db):
    organisation_id = _organisation(db)
    team_id = _team(db, organisation_id)
    source_id = _source(db, team_id, "github", "pytorch")
    run_id = _run(db, source_id, team_id)
    _raw(db, run_id, source_id, team_id, "1001")

    with pytest.raises(IntegrityError):
        with db.begin_nested():
            _raw(db, run_id, source_id, team_id, "1001")


def test_same_provider_record_is_allowed_in_a_later_run(db):
    organisation_id = _organisation(db)
    team_id = _team(db, organisation_id)
    source_id = _source(db, team_id, "github", "pytorch")
    first_run = _run(db, source_id, team_id)
    second_run = _run(db, source_id, team_id)

    _raw(db, first_run, source_id, team_id, "1001", '{"id": 1001, "stargazers_count": 50}')
    _raw(db, second_run, source_id, team_id, "1001", '{"id": 1001, "stargazers_count": 62}')

    count = db.execute(
        text(
            """
            SELECT count(*)
            FROM raw_records
            WHERE provider_record_id = '1001'
              AND monitored_source_id = :source_id
            """
        ),
        {"source_id": source_id},
    ).scalar_one()

    assert count == 2


def test_raw_payload_must_be_a_json_object(db):
    organisation_id = _organisation(db)
    team_id = _team(db, organisation_id)
    source_id = _source(db, team_id, "huggingface", "bert")
    run_id = _run(db, source_id, team_id)

    with pytest.raises(IntegrityError):
        with db.begin_nested():
            _raw(db, run_id, source_id, team_id, "example/model", "[]")


def test_run_team_must_match_the_source_team(db):
    organisation_id = _organisation(db)
    team_a = _team(db, organisation_id)
    team_b = _team(db, organisation_id)
    source_id = _source(db, team_a, "github", "pytorch")

    with pytest.raises(IntegrityError):
        with db.begin_nested():
            _run(db, source_id, team_b)


def test_unknown_collection_run_is_rejected(db):
    organisation_id = _organisation(db)
    team_id = _team(db, organisation_id)
    source_id = _source(db, team_id, "github", "pytorch")

    with pytest.raises(IntegrityError):
        with db.begin_nested():
            _raw(db, uuid.uuid4(), source_id, team_id, "1001")


def test_processed_record_can_reference_its_own_raw_record(db):
    organisation_id = _organisation(db)
    team_id = _team(db, organisation_id)
    source_id = _source(db, team_id, "github", "pytorch")
    run_id = _run(db, source_id, team_id)
    raw_id = _raw(db, run_id, source_id, team_id, "1001")

    db.execute(
        text(
            """
            INSERT INTO processed_records (
                raw_record_id,
                collection_run_id,
                team_id,
                status
            )
            VALUES (:raw_id, :run_id, :team_id, 'pending')
            """
        ),
        {"raw_id": raw_id, "run_id": run_id, "team_id": team_id},
    )


def test_processed_record_cannot_claim_another_run(db):
    organisation_id = _organisation(db)
    team_id = _team(db, organisation_id)
    source_id = _source(db, team_id, "github", "pytorch")
    first_run = _run(db, source_id, team_id)
    second_run = _run(db, source_id, team_id)
    raw_id = _raw(db, first_run, source_id, team_id, "1001")

    with pytest.raises(IntegrityError):
        with db.begin_nested():
            db.execute(
                text(
                    """
                    INSERT INTO processed_records (
                        raw_record_id,
                        collection_run_id,
                        team_id,
                        status
                    )
                    VALUES (:raw_id, :run_id, :team_id, 'pending')
                    """
                ),
                {
                    "raw_id": raw_id,
                    "run_id": second_run,
                    "team_id": team_id,
                },
            )

def test_cross_team_watchlist_is_rejected(db):
    organisation_id = _organisation(db)
    team_a = _team(db, organisation_id)
    team_b = _team(db, organisation_id)
    user_id = _user(db)
    _membership(db, user_id, team_a, "member")
    source_b = _source(db, team_b, "huggingface", "bert")

    with pytest.raises(IntegrityError):
        with db.begin_nested():
            _watch(db, user_id, source_b, team_b)

    with pytest.raises(IntegrityError):
        with db.begin_nested():
            _watch(db, user_id, source_b, team_a)


def test_watchlist_is_allowed_for_a_member_of_the_source_team(db):
    organisation_id = _organisation(db)
    team_id = _team(db, organisation_id)
    user_id = _user(db)
    _membership(db, user_id, team_id, "member")
    source_id = _source(db, team_id, "stackexchange", "pandas")

    _watch(db, user_id, source_id, team_id)

def test_failed_collection_requires_error_type(db):
    organisation_id = _organisation(db)
    team_id = _team(db, organisation_id)
    source_id = _source(db, team_id, "github", "pytorch")

    run_id = _run(
        db, source_id, team_id, status="failed"
    )

    with pytest.raises(IntegrityError):
        db.execute(
            text("""
                UPDATE collection_runs
                SET error_type = NULL
                WHERE id = :id
            """),
            {"id": run_id}
        )


def test_processed_record_requires_summary(db):
    organisation_id = _organisation(db)
    team_id = _team(db, organisation_id)
    source_id = _source(db, team_id, "github", "pytorch")

    run_id = _run(db, source_id, team_id)

    raw_id = _raw(
        db, run_id, source_id, team_id, "1001"
    )

    with pytest.raises(IntegrityError):
        db.execute(
            text("""
                INSERT INTO processed_records (
                    raw_record_id,
                    collection_run_id,
                    team_id,
                    status,
                    processed_at,
                    summary
                )
                VALUES (
                    :raw_id,
                    :run_id,
                    :team_id,
                    'processed',
                    now(),
                    NULL
                )
            """),
            {
                "raw_id": raw_id,
                "run_id": run_id,
                "team_id": team_id
            }
        )