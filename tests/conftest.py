"""Shared pytest setup.

The shell marker is recorded here, before test modules import the Day 1
collectors. Those collectors call load_dotenv() and would otherwise hide
an unset shell DATABASE_URL.
"""

import os

if "TDH_SHELL_DATABASE_URL_PRESENT" not in os.environ:
    database_url = os.environ.get("DATABASE_URL", "")
    os.environ["TDH_SHELL_DATABASE_URL_PRESENT"] = (
        "1" if database_url.strip() else "0"
    )


def pytest_configure(config):
    config.addinivalue_line(
        "markers",
        "postgresql: requires a shell DATABASE_URL and database/schema.sql",
    )
