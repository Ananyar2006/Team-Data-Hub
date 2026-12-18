import os
import uuid

import pytest
from sqlalchemy import text

from database.connection import get_engine
from auth.permissions import (
    get_team_role,
    require_team_access,
    require_manager_access
)
from database.queries import (
    get_organisations,
    get_teams,
    get_dashboard_records,
    get_source_summary,
    get_collection_history
)


pytestmark = [
    pytest.mark.postgresql,
    pytest.mark.skipif(
        os.environ.get("TDH_SHELL_DATABASE_URL_PRESENT") != "1",
        reason="Test database URL is not configured"
    )
]


@pytest.fixture
def access_data():
    engine = get_engine()
    suffix = uuid.uuid4().hex[:10]

    with engine.connect() as connection:
        database = connection.execute(
            text("SELECT current_database()")
        ).scalar_one()

    if database != "team_data_hub_test":
        pytest.fail("Permission tests require the test database")

    with engine.begin() as connection:
        organisations = []
        teams = []
        users = {}

        for number in range(2):
            org_id = connection.execute(
                text("""
                    INSERT INTO organisations (name)
                    VALUES (:name)
                    RETURNING id
                """),
                {"name": f"RBAC Org {suffix}-{number}"}
            ).scalar_one()

            organisations.append(org_id)

        for number, org_id in enumerate([
            organisations[0],
            organisations[0],
            organisations[1]
        ]):
            team_id = connection.execute(
                text("""
                    INSERT INTO teams (organisation_id, name)
                    VALUES (:org, :name)
                    RETURNING id
                """),
                {
                    "org": org_id,
                    "name": f"RBAC Team {suffix}-{number}"
                }
            ).scalar_one()

            teams.append(team_id)

        for role in ("admin", "manager", "member", "outsider"):
            users[role] = connection.execute(
                text("""
                    INSERT INTO users (
                        email, display_name,
                        is_application_admin
                    )
                    VALUES (:email, :name, :admin)
                    RETURNING id
                """),
                {
                    "email": f"{role}-{suffix}@example.com",
                    "name": role.title(),
                    "admin": role == "admin"
                }
            ).scalar_one()

        for role in ("manager", "member"):
            connection.execute(
                text("""
                    INSERT INTO team_memberships (
                        user_id, team_id, role
                    )
                    VALUES (:user, :team, :role)
                """),
                {
                    "user": users[role],
                    "team": teams[0],
                    "role": role
                }
            )

    try:
        yield {
            "organisations": organisations,
            "teams": teams,
            "users": users
        }

    finally:
        with engine.begin() as connection:
            for user_id in users.values():
                connection.execute(
                    text("""
                        DELETE FROM team_memberships
                        WHERE user_id = :id
                    """),
                    {"id": user_id}
                )

                connection.execute(
                    text("DELETE FROM users WHERE id = :id"),
                    {"id": user_id}
                )

            for team_id in teams:
                connection.execute(
                    text("DELETE FROM teams WHERE id = :id"),
                    {"id": team_id}
                )

            for org_id in organisations:
                connection.execute(
                    text("DELETE FROM organisations WHERE id = :id"),
                    {"id": org_id}
                )


def test_admin_access_all_teams(access_data):
    user = access_data["users"]["admin"]

    for team in access_data["teams"]:
        assert require_team_access(user, team) == "admin"


def test_manager_role(access_data):
    assert get_team_role(
        access_data["users"]["manager"],
        access_data["teams"][0]
    ) == "manager"


def test_member_role(access_data):
    assert get_team_role(
        access_data["users"]["member"],
        access_data["teams"][0]
    ) == "member"


def test_manager_cannot_access_other_team(access_data):
    with pytest.raises(PermissionError):
        require_team_access(
            access_data["users"]["manager"],
            access_data["teams"][1]
        )


def test_member_cannot_access_other_organisation(access_data):
    with pytest.raises(PermissionError):
        require_team_access(
            access_data["users"]["member"],
            access_data["teams"][2]
        )


def test_outsider_denied(access_data):
    with pytest.raises(PermissionError):
        require_team_access(
            access_data["users"]["outsider"],
            access_data["teams"][0]
        )


def test_manager_operations_allowed(access_data):
    assert require_manager_access(
        access_data["users"]["manager"],
        access_data["teams"][0]
    ) == "manager"


def test_member_management_denied(access_data):
    with pytest.raises(PermissionError):
        require_manager_access(
            access_data["users"]["member"],
            access_data["teams"][0]
        )


def test_organisation_filter(access_data):
    organisations = get_organisations(
        access_data["users"]["member"]
    )

    assert set(organisations["id"]) == {
        access_data["organisations"][0]
    }


def test_team_filter(access_data):
    teams = get_teams(
        access_data["users"]["member"],
        access_data["organisations"][0]
    )

    assert set(teams["id"]) == {
        access_data["teams"][0]
    }


def test_other_organisation_hidden(access_data):
    teams = get_teams(
        access_data["users"]["member"],
        access_data["organisations"][1]
    )

    assert teams.empty


@pytest.mark.parametrize("query", [
    get_dashboard_records,
    get_source_summary,
    get_collection_history
])
def test_unauthorised_queries_denied(access_data, query):
    with pytest.raises(PermissionError):
        query(
            access_data["users"]["member"],
            access_data["teams"][2]
        )