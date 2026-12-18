from unittest.mock import patch

import requests

from ingestion.collector import collect_configured_sources
from database.storage import get_record_id

import pytest


def sample_source():
    return {
        "id": "source-1",
        "team_id": "team-1",
        "provider": "github",
        "source_key": "pytorch"
    }


def test_github_record_id():
    assert get_record_id("github", {"id": 123}) == "123"


def test_huggingface_record_id():
    assert get_record_id(
        "huggingface", {"id": "example/model"}
    ) == "example/model"


def test_stackexchange_record_id():
    assert get_record_id(
        "stackexchange", {"question_id": 456}
    ) == "456"


def test_missing_record_id():
    with pytest.raises(ValueError):
        get_record_id("github", {})


def test_record_id_too_long():
    with pytest.raises(ValueError):
        get_record_id("huggingface", {"id": "a" * 201})


@patch("ingestion.collector.save_collection")
@patch("ingestion.collector.fetch_github_repositories")
@patch("ingestion.collector.start_collection")
@patch("ingestion.collector.get_enabled_sources")
def test_successful_collection(
    sources, start, fetch, save
):
    sources.return_value = [sample_source()]
    start.return_value = "run-1"

    fetch.return_value = [
        {"id": 101, "private": False}
    ]

    save.return_value = 1

    result = collect_configured_sources()

    assert result["successful"] == 1
    assert result["failed"] == 0
    assert result["records_saved"] == 1

    save.assert_called_once_with(
        sample_source(),
        "run-1",
        [{"id": 101, "private": False}]
    )


@patch("ingestion.collector.fail_collection")
@patch("ingestion.collector.fetch_github_repositories")
@patch("ingestion.collector.start_collection")
@patch("ingestion.collector.get_enabled_sources")
def test_failed_collection(
    sources, start, fetch, fail
):
    sources.return_value = [sample_source()]
    start.return_value = "run-1"

    fetch.side_effect = requests.exceptions.Timeout()

    result = collect_configured_sources()

    assert result["successful"] == 0
    assert result["failed"] == 1

    fail.assert_called_once_with("run-1", "Timeout")


@patch("ingestion.collector.save_collection")
@patch("ingestion.collector.fetch_github_repositories")
@patch("ingestion.collector.start_collection")
@patch("ingestion.collector.get_enabled_sources")
def test_private_records_excluded(
    sources, start, fetch, save
):
    sources.return_value = [sample_source()]
    start.return_value = "run-1"

    fetch.return_value = [
        {"id": 101, "private": False},
        {"id": 102, "private": True},
        {"id": 103}
    ]

    save.return_value = 1

    collect_configured_sources()

    save.assert_called_once_with(
        sample_source(),
        "run-1",
        [{"id": 101, "private": False}]
    )


@patch("ingestion.collector.get_enabled_sources")
def test_no_enabled_sources(sources):
    sources.return_value = []

    result = collect_configured_sources()

    assert result == {
        "sources": 0,
        "successful": 0,
        "failed": 0,
        "records_saved": 0
    }