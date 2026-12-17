import re
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]

TABLES = (
    "organisations",
    "teams",
    "users",
    "team_memberships",
    "monitored_sources",
    "collection_runs",
    "raw_records",
    "processed_records",
    "user_watchlists",
)


def _compact(path):
    text = (ROOT / path).read_text(encoding="utf-8")
    return text, re.sub(r"\s+", " ", text.lower())


def test_schema_defines_the_relational_model():
    original, schema = _compact("database/schema.sql")

    for table in TABLES:
        assert f"create table if not exists {table}" in schema

    assert "provider in ('github', 'huggingface', 'stackexchange')" in schema
    assert "role in ('manager', 'member')" in schema
    assert "is_application_admin" in schema
    assert "jsonb" in schema
    assert "timestamptz" in schema
    assert "gen_random_uuid()" in schema
    assert "create index if not exists" in schema
    assert "pg_constraint" in schema
    assert "enable row level security" not in schema
    assert not re.search(r"(?im)^\s*drop\s+", original)
    assert "password" not in schema
    assert "api_key" not in schema
    assert original.count("$sql$") % 2 == 0
    assert original.count("$function$") % 2 == 0
    assert original.count("$apply$") % 2 == 0


def test_seed_is_repeatable_and_fictional():
    original, seed = _compact("database/seed.sql")

    assert "on conflict" in seed
    assert "do nothing" in seed
    assert "'github'" in seed
    assert "'huggingface'" in seed
    assert "'stackexchange'" in seed
    assert "avery.quinn@example.com" in seed
    assert "is_application_admin" in seed
    assert "password" not in seed
    assert "api_key" not in seed
    assert not re.search(r"(?im)^\s*drop\s+", original)


def test_env_example_has_an_empty_database_url():
    example = (ROOT / ".env.example").read_text(encoding="utf-8")

    assert "GITHUB_TOKEN=" in example
    assert "HUGGINGFACE_TOKEN=" in example
    assert "STACKEXCHANGE_KEY=" in example
    assert "DATABASE_URL=" in example
    assert "DATABASE_URL=postgresql" not in example
