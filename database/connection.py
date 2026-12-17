"""SQLAlchemy engine for the Team Data Hub database.

The tables are created from database/schema.sql. This module does not
create tables and does not connect when it is imported.
"""

import logging
import os
import threading
from urllib.parse import urlparse

from dotenv import load_dotenv
from sqlalchemy import create_engine, text
from sqlalchemy.engine import Engine

logger = logging.getLogger(__name__)

# One local Streamlit process. The cap is 15 connections (5 + 10).
POOL_SIZE = 5
MAX_OVERFLOW = 10

_engine = None
_engine_lock = threading.Lock()


def get_database_url() -> str:
    """Return DATABASE_URL, rewritten to the psycopg 3 driver.

    Existing environment variables win over a .env file. The URL is
    never included in an error message.
    """

    load_dotenv(override=False)

    url = os.getenv("DATABASE_URL")

    if url is None or not url.strip():
        raise RuntimeError(
            "DATABASE_URL is not set. "
            "Set it in the environment before using the database."
        )

    return _with_psycopg_driver(url.strip())


def get_engine() -> Engine:
    """Return the shared engine, creating it on the first call.

    Creating the engine does not open a connection. Call
    check_connection() to run SELECT 1.
    """

    global _engine

    if _engine is not None:
        return _engine

    with _engine_lock:
        if _engine is None:
            url = get_database_url()
            _engine = create_engine(
                url,
                pool_pre_ping=True,
                pool_size=POOL_SIZE,
                max_overflow=MAX_OVERFLOW,
                echo=False,
                hide_parameters=True,
            )
            _log_connection_target(url)

        return _engine


def check_connection() -> bool:
    """Return True when the database answers SELECT 1.

    Raises the driver error when the database cannot be reached.
    This is not called on import.
    """

    engine = get_engine()

    with engine.connect() as connection:
        connection.execute(text("SELECT 1"))

    return True


def dispose_engine() -> None:
    """Close the shared engine and clear the cache.

    Tests use this so one case cannot reuse another case's engine.
    """

    global _engine

    with _engine_lock:
        engine = _engine
        _engine = None

    if engine is not None:
        engine.dispose()


def _with_psycopg_driver(url: str) -> str:
    """Use postgresql+psycopg without changing the rest of the URL."""

    if url.startswith("postgresql+psycopg://"):
        return url

    if url.startswith("postgresql://"):
        return "postgresql+psycopg://" + url[len("postgresql://"):]

    if url.startswith("postgres://"):
        return "postgresql+psycopg://" + url[len("postgres://"):]

    raise RuntimeError(
        "DATABASE_URL must start with postgresql://, postgres://, "
        "or postgresql+psycopg://."
    )


def _log_connection_target(url: str) -> None:
    """Log the host and database name, never the user or password."""

    try:
        parsed = urlparse(url)
        host = parsed.hostname or "local socket"
        database_name = parsed.path.lstrip("/") or "unknown database"
    except ValueError:
        logger.info("Database engine created")
        return

    logger.info(
        "Database engine created for host %s and database %s",
        host,
        database_name,
    )
