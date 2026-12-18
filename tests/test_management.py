import pytest
from contextlib import contextmanager

from database import queries
from auth import permissions

from test_database_constraints import (
    postgres_engine,
    db,
    _organisation,
    _team,
    _user,
    _membership,
    _source,
    pytestmark
)


@pytest.fixture
def setup_management(db, monkeypatch):

    database = db.exec_driver_sql(
        "SELECT current_database()"
    ).scalar_one()

    if database != "team_data_hub_test":
        pytest.fail("A separate test database is required.")

    class TestEngine:
        @contextmanager
        def connect(self):
            yield db

        @contextmanager
        def begin(self):
            with db.begin_nested():
                yield db

    engine = TestEngine()

    monkeypatch.setattr(queries, "get_engine", lambda: engine)
    monkeypatch.setattr(permissions, "get_engine", lambda: engine)

    organisation = _organisation(db)
    team = _team(db, organisation)

    other_org = _organisation(db)
    other_team = _team(db, other_org)

    admin = _user(db, is_application_admin=True)
    manager = _user(db)
    member = _user(db)
    outsider = _user(db)

    _membership(db, manager, team, "manager")
    _membership(db, member, team, "member")
    _membership(db, outsider, other_team, "member")

    source = _source(db, team, "github", "pytorch")
    other_source = _source(
        db, other_team, "github", "microsoft"
    )

    return {
        "team": team,
        "other_team": other_team,
        "admin": admin,
        "manager": manager,
        "member": member,
        "outsider": outsider,
        "source": source,
        "other_source": other_source
    }


def test_admin_can_disable_source(setup_management):
    s = setup_management

    queries.set_source_enabled(
        s["admin"], s["team"], s["source"], False
    )

    sources = queries.get_monitored_sources(
        s["admin"], s["team"]
    )

    assert not bool(sources.iloc[0]["enabled"])


def test_manager_can_enable_source(setup_management):
    s = setup_management

    queries.set_source_enabled(
        s["manager"], s["team"], s["source"], False
    )

    queries.set_source_enabled(
        s["manager"], s["team"], s["source"], True
    )

    sources = queries.get_monitored_sources(
        s["manager"], s["team"]
    )

    assert bool(sources.iloc[0]["enabled"])


def test_member_cannot_manage_source(setup_management):
    s = setup_management

    with pytest.raises(PermissionError):
        queries.set_source_enabled(
            s["member"], s["team"], s["source"], False
        )


def test_manager_cannot_modify_other_team(setup_management):
    s = setup_management

    with pytest.raises(PermissionError):
        queries.set_source_enabled(
            s["manager"],
            s["other_team"],
            s["other_source"],
            False
        )


def test_mismatched_source_and_team_denied(setup_management):
    s = setup_management

    with pytest.raises(PermissionError):
        queries.set_source_enabled(
            s["admin"],
            s["team"],
            s["other_source"],
            False
        )


def test_manager_can_view_members(setup_management):
    s = setup_management

    members = queries.get_team_members(
        s["manager"], s["team"]
    )

    assert len(members) == 2
    assert set(members["role"]) == {"manager", "member"}


def test_member_cannot_view_management(setup_management):
    s = setup_management

    with pytest.raises(PermissionError):
        queries.get_team_members(
            s["member"], s["team"]
        )


def test_add_watchlist(setup_management):
    s = setup_management

    assert queries.add_to_watchlist(
        s["member"], s["team"], s["source"]
    )

    watchlist = queries.get_watchlist(
        s["member"], s["team"]
    )

    assert len(watchlist) == 1
    assert watchlist.iloc[0]["id"] == s["source"]


def test_duplicate_watchlist_prevented(setup_management):
    s = setup_management

    assert queries.add_to_watchlist(
        s["member"], s["team"], s["source"]
    )

    assert not queries.add_to_watchlist(
        s["member"], s["team"], s["source"]
    )


def test_remove_watchlist(setup_management):
    s = setup_management

    queries.add_to_watchlist(
        s["member"], s["team"], s["source"]
    )

    assert queries.remove_from_watchlist(
        s["member"], s["team"], s["source"]
    )

    assert queries.get_watchlist(
        s["member"], s["team"]
    ).empty


def test_watchlist_isolation(setup_management):
    s = setup_management

    queries.add_to_watchlist(
        s["member"], s["team"], s["source"]
    )

    assert queries.get_watchlist(
        s["manager"], s["team"]
    ).empty

    assert not queries.remove_from_watchlist(
        s["manager"], s["team"], s["source"]
    )

    assert len(queries.get_watchlist(
        s["member"], s["team"]
    )) == 1


def test_cross_team_watchlist_denied(setup_management):
    s = setup_management

    assert not queries.add_to_watchlist(
        s["outsider"], s["team"], s["source"]
    )


def test_disabled_source_cannot_be_saved(setup_management):
    s = setup_management

    queries.set_source_enabled(
        s["admin"], s["team"], s["source"], False
    )

    assert not queries.add_to_watchlist(
        s["member"], s["team"], s["source"]
    )


def test_admin_requires_membership_for_watchlist(setup_management):
    s = setup_management

    assert not queries.add_to_watchlist(
        s["admin"], s["team"], s["source"]
    )


def test_outsider_cannot_view_watchlist(setup_management):
    s = setup_management

    with pytest.raises(PermissionError):
        queries.get_watchlist(
            s["outsider"], s["team"]
        )