import ast
import logging
import subprocess
import sys
from pathlib import Path
from unittest.mock import MagicMock

import pytest

from database import connection


ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(autouse=True)
def _isolate_engine(monkeypatch):
    """Keep unit tests off the real .env file and the real database."""

    monkeypatch.setattr(connection, "load_dotenv", lambda *args, **kwargs: False)
    connection.dispose_engine()
    yield
    connection.dispose_engine()


def test_import_does_not_connect_or_load_configuration():
    source = (ROOT / "database" / "connection.py").read_text(encoding="utf-8")
    tree = ast.parse(source)
    calls = set()

    for node in tree.body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            continue

        for child in ast.walk(node):
            if not isinstance(child, ast.Call):
                continue

            func = child.func

            if isinstance(func, ast.Name):
                calls.add(func.id)
            elif isinstance(func, ast.Attribute):
                calls.add(func.attr)

    assert calls.isdisjoint(
        {
            "create_engine",
            "get_engine",
            "check_connection",
            "connect",
            "load_dotenv",
            "print",
        }
    )

    script = """
import sqlalchemy
calls = []

def wrapped(*args, **kwargs):
    calls.append(1)
    raise RuntimeError("create_engine called")

sqlalchemy.create_engine = wrapped
import database.connection as connection
assert connection._engine is None
assert calls == []
"""

    completed = subprocess.run(
        [sys.executable, "-c", script],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=False,
    )

    assert completed.returncode == 0, completed.stderr


def test_engine_is_created_lazily_and_reused(monkeypatch):
    monkeypatch.setenv(
        "DATABASE_URL",
        "postgresql+psycopg://app-user:test-only@db.example:5432/team_data_hub",
    )
    created = {}

    def fake_create(url, **kwargs):
        created["url"] = url
        created["kwargs"] = kwargs
        return MagicMock()

    monkeypatch.setattr(connection, "create_engine", fake_create)

    assert connection._engine is None

    first = connection.get_engine()
    second = connection.get_engine()

    assert first is second
    first.connect.assert_not_called()
    assert created["url"].startswith("postgresql+psycopg://")


def test_missing_database_url_raises_a_clear_error(monkeypatch):
    monkeypatch.delenv("DATABASE_URL", raising=False)

    with pytest.raises(RuntimeError, match="DATABASE_URL is not set"):
        connection.get_database_url()


def test_blank_database_url_raises_a_clear_error(monkeypatch):
    monkeypatch.setenv("DATABASE_URL", "   ")

    with pytest.raises(RuntimeError, match="DATABASE_URL is not set"):
        connection.get_database_url()


def test_database_url_is_not_logged(monkeypatch, caplog):
    url = "postgresql://app-user:test-only@db.example:5432/team_data_hub"
    monkeypatch.setenv("DATABASE_URL", url)
    monkeypatch.setattr(connection, "create_engine", lambda *args, **kwargs: MagicMock())

    with caplog.at_level(logging.DEBUG, logger="database.connection"):
        connection.get_engine()

    logged = caplog.text

    assert "test-only" not in logged
    assert "app-user" not in logged
    assert url not in logged
    assert "postgresql://" not in logged
    assert "postgresql+psycopg://" not in logged
    assert "db.example" in logged
    assert "team_data_hub" in logged


def test_pool_settings_are_explicit(monkeypatch):
    monkeypatch.setenv(
        "DATABASE_URL",
        "postgresql+psycopg://app-user:test-only@localhost:5432/team_data_hub",
    )
    captured = {}

    def fake_create(url, **kwargs):
        captured.update(kwargs)
        return MagicMock()

    monkeypatch.setattr(connection, "create_engine", fake_create)
    connection.get_engine()

    assert captured["pool_pre_ping"] is True
    assert captured["pool_size"] == connection.POOL_SIZE == 5
    assert captured["max_overflow"] == connection.MAX_OVERFLOW == 10
    assert captured["echo"] is False
    assert captured["hide_parameters"] is True


@pytest.mark.parametrize(
    ("configured", "expected_prefix"),
    [
        (
            "postgresql://app-user:test-only@localhost:5432/team_data_hub",
            "postgresql+psycopg://",
        ),
        (
            "postgres://app-user:test-only@localhost:5432/team_data_hub",
            "postgresql+psycopg://",
        ),
        (
            "postgresql+psycopg://app-user:test-only@localhost:5432/team_data_hub",
            "postgresql+psycopg://",
        ),
    ],
)
def test_driver_is_psycopg(monkeypatch, configured, expected_prefix):
    monkeypatch.setenv("DATABASE_URL", configured)

    assert connection.get_database_url().startswith(expected_prefix)


def test_non_postgresql_url_does_not_echo_the_value(monkeypatch):
    monkeypatch.setenv("DATABASE_URL", "mysql://app-user:test-only@localhost/team_data_hub")

    with pytest.raises(RuntimeError) as caught:
        connection.get_database_url()

    message = str(caught.value)

    assert "postgresql" in message
    assert "test-only" not in message
    assert "mysql://" not in message


def test_dotenv_does_not_override_existing_environment(monkeypatch):
    seen = {}

    def spy(*args, **kwargs):
        seen["override"] = kwargs.get("override")
        return False

    monkeypatch.setattr(connection, "load_dotenv", spy)
    monkeypatch.setenv(
        "DATABASE_URL",
        "postgresql+psycopg://app-user:test-only@localhost/team_data_hub",
    )

    connection.get_database_url()

    assert seen["override"] is False


def test_check_connection_runs_select_1_only_when_called(monkeypatch):
    executed = []

    class FakeConnection:
        def execute(self, statement):
            executed.append(str(statement))

        def __enter__(self):
            return self

        def __exit__(self, exc_type, exc, traceback):
            return False

    engine = MagicMock()
    engine.connect.return_value = FakeConnection()
    monkeypatch.setattr(connection, "get_engine", lambda: engine)

    assert executed == []
    assert connection.check_connection() is True
    assert executed == ["SELECT 1"]
    engine.connect.assert_called_once()
