from unittest.mock import patch
from ingestion.huggingface import fetch_huggingface_models
from ingestion.stackexchange import fetch_stackexchange_questions

import pytest
import requests

from ingestion.github import fetch_github_repositories


@patch("ingestion.github.requests.get")
def test_github_success(mock_get):
    sample_data = [
        {
            "id": 101,
            "name": "sample-repository",
            "stargazers_count": 50
        }
    ]

    mock_get.return_value.json.return_value = sample_data

    result = fetch_github_repositories("google", 5)

    assert result == sample_data
    mock_get.assert_called_once()


@pytest.mark.parametrize("owner", ["", "google/test", None])
def test_github_invalid_owner(owner):
    with pytest.raises(ValueError):
        fetch_github_repositories(owner)


@pytest.mark.parametrize("limit", [0, 101, -1, True, "5"])
def test_github_invalid_limit(limit):
    with pytest.raises(ValueError):
        fetch_github_repositories("google", limit)


@patch("ingestion.github.requests.get")
def test_github_timeout(mock_get):
    mock_get.side_effect = requests.exceptions.Timeout

    with pytest.raises(requests.exceptions.Timeout):
        fetch_github_repositories("google")


@patch("ingestion.github.requests.get")
def test_github_invalid_response(mock_get):
    mock_get.return_value.json.return_value = {
        "message": "Unexpected response"
    }

    with pytest.raises(ValueError):
        fetch_github_repositories("google")


@patch("ingestion.github.requests.get")
def test_github_http_error(mock_get):
    mock_get.return_value.raise_for_status.side_effect = (
        requests.exceptions.HTTPError("Provider request failed")
    )

    with pytest.raises(requests.exceptions.HTTPError):
        fetch_github_repositories("google")


@patch("ingestion.huggingface.requests.get")
def test_huggingface_success(mock_get):
    sample_data = [
        {
            "id": "example/bert-model",
            "downloads": 5000,
            "likes": 100,
            "pipeline_tag": "fill-mask"
        }
    ]

    mock_get.return_value.json.return_value = sample_data

    result = fetch_huggingface_models("bert", 5)

    assert result == sample_data
    mock_get.assert_called_once()

@pytest.mark.parametrize("search", ["", "   ", None, "a" * 101])
def test_huggingface_invalid_search(search):
    with pytest.raises(ValueError):
        fetch_huggingface_models(search)

@pytest.mark.parametrize("limit", [0, 101, True, "5"])
def test_huggingface_invalid_limit(limit):
    with pytest.raises(ValueError):
        fetch_huggingface_models("bert", limit)

@patch("ingestion.huggingface.requests.get")
def test_huggingface_empty_results(mock_get):
    mock_get.return_value.json.return_value = []

    assert fetch_huggingface_models("bert") == []

@patch("ingestion.huggingface.requests.get")
def test_huggingface_timeout(mock_get):
    mock_get.side_effect = requests.exceptions.Timeout

    with pytest.raises(requests.exceptions.Timeout):
        fetch_huggingface_models("bert")

@patch("ingestion.huggingface.requests.get")
def test_huggingface_invalid_response(mock_get):
    mock_get.return_value.json.return_value = {
        "error": "Unexpected response"
    }

    with pytest.raises(ValueError):
        fetch_huggingface_models("bert")

@patch("ingestion.huggingface.requests.get")
def test_huggingface_invalid_records(mock_get):
    mock_get.return_value.json.return_value = ["invalid record"]

    with pytest.raises(ValueError):
        fetch_huggingface_models("bert")

@patch("ingestion.huggingface.requests.get")
def test_huggingface_http_error(mock_get):
    mock_get.return_value.raise_for_status.side_effect = (
        requests.exceptions.HTTPError("Provider request failed")
    )

    with pytest.raises(requests.exceptions.HTTPError):
        fetch_huggingface_models("bert")


@patch("ingestion.stackexchange.requests.get")
def test_stackexchange_success(mock_get):
    sample_questions = [
        {
            "question_id": 101,
            "title": "How does Python work?",
            "answer_count": 3,
            "score": 10
        }
    ]

    mock_get.return_value.json.return_value = {
        "items": sample_questions,
        "has_more": False,
        "quota_remaining": 299
    }

    result = fetch_stackexchange_questions("python", 5)

    assert result == sample_questions
    mock_get.assert_called_once()


@pytest.mark.parametrize("tag", ["", "   ", None, "python/sql"])
def test_stackexchange_invalid_tag(tag):
    with pytest.raises(ValueError):
        fetch_stackexchange_questions(tag)


@pytest.mark.parametrize("limit", [0, 101, True, "5"])
def test_stackexchange_invalid_limit(limit):
    with pytest.raises(ValueError):
        fetch_stackexchange_questions("python", limit)


@patch("ingestion.stackexchange.requests.get")
def test_stackexchange_empty_results(mock_get):
    mock_get.return_value.json.return_value = {
        "items": []
    }

    assert fetch_stackexchange_questions("python") == []


@patch("ingestion.stackexchange.requests.get")
def test_stackexchange_invalid_response(mock_get):
    mock_get.return_value.json.return_value = []

    with pytest.raises(ValueError):
        fetch_stackexchange_questions("python")


@patch("ingestion.stackexchange.requests.get")
def test_stackexchange_missing_items(mock_get):
    mock_get.return_value.json.return_value = {}

    with pytest.raises(ValueError):
        fetch_stackexchange_questions("python")


@patch("ingestion.stackexchange.requests.get")
def test_stackexchange_invalid_records(mock_get):
    mock_get.return_value.json.return_value = {
        "items": ["invalid record"]
    }

    with pytest.raises(ValueError):
        fetch_stackexchange_questions("python")


@patch("ingestion.stackexchange.requests.get")
def test_stackexchange_timeout(mock_get):
    mock_get.side_effect = requests.exceptions.Timeout

    with pytest.raises(requests.exceptions.Timeout):
        fetch_stackexchange_questions("python")


@patch("ingestion.stackexchange.requests.get")
def test_stackexchange_http_error(mock_get):
    mock_get.return_value.raise_for_status.side_effect = (
        requests.exceptions.HTTPError("Provider request failed")
    )

    with pytest.raises(requests.exceptions.HTTPError):
        fetch_stackexchange_questions("python")


@patch("ingestion.stackexchange.requests.get")
def test_stackexchange_api_error(mock_get):
    mock_get.return_value.json.return_value = {
        "error_id": 502,
        "error_message": "Request throttled"
    }

    with pytest.raises(ValueError):
        fetch_stackexchange_questions("python")


@patch("ingestion.stackexchange.time.sleep")
@patch("ingestion.stackexchange.requests.get")
def test_stackexchange_backoff(mock_get, mock_sleep):
    mock_get.return_value.json.return_value = {
        "items": [],
        "backoff": 10
    }

    fetch_stackexchange_questions("python")

    mock_sleep.assert_called_once_with(10)
