from unittest.mock import patch

import requests

from ingestion.pipeline import collect_all


@patch("ingestion.pipeline.fetch_stackexchange_questions")
@patch("ingestion.pipeline.fetch_huggingface_models")
@patch("ingestion.pipeline.fetch_github_repositories")
def test_all_providers_success(mock_github, mock_hf, mock_stack):

    mock_github.return_value = [{"id": 101}]
    mock_hf.return_value = [{"id": "example/model"}]
    mock_stack.return_value = [{"question_id": 201}]

    results = collect_all("pytorch", "bert", "pytorch", 5)

    assert len(results) == 3

    for result in results.values():
        assert result["status"] == "success"
        assert result["count"] == 1

    assert results["github"]["records"] == [{"id": 101}]

    mock_github.assert_called_once_with("pytorch", 5)
    mock_hf.assert_called_once_with("bert", 5)
    mock_stack.assert_called_once_with("pytorch", 5)


@patch("ingestion.pipeline.fetch_stackexchange_questions")
@patch("ingestion.pipeline.fetch_huggingface_models")
@patch("ingestion.pipeline.fetch_github_repositories")
def test_single_provider_failure(mock_github, mock_hf, mock_stack):

    mock_github.return_value = [{"id": 101}]
    mock_hf.side_effect = requests.exceptions.Timeout
    mock_stack.return_value = [{"question_id": 201}]

    results = collect_all("pytorch", "bert", "pytorch")

    assert results["github"]["status"] == "success"
    assert results["huggingface"]["status"] == "failed"
    assert results["huggingface"]["error"] == "Timeout"
    assert results["stackexchange"]["status"] == "success"


@patch("ingestion.pipeline.fetch_stackexchange_questions")
@patch("ingestion.pipeline.fetch_huggingface_models")
@patch("ingestion.pipeline.fetch_github_repositories")
def test_all_providers_fail(mock_github, mock_hf, mock_stack):

    mock_github.side_effect = requests.exceptions.HTTPError
    mock_hf.side_effect = requests.exceptions.Timeout
    mock_stack.side_effect = requests.exceptions.ConnectionError

    results = collect_all("pytorch", "bert", "pytorch")

    for result in results.values():
        assert result["status"] == "failed"
        assert result["count"] == 0
        assert result["records"] == []


@patch("ingestion.pipeline.fetch_stackexchange_questions")
@patch("ingestion.pipeline.fetch_huggingface_models")
@patch("ingestion.pipeline.fetch_github_repositories")
def test_empty_results(mock_github, mock_hf, mock_stack):

    mock_github.return_value = []
    mock_hf.return_value = []
    mock_stack.return_value = []

    results = collect_all("pytorch", "bert", "pytorch")

    for result in results.values():
        assert result["status"] == "success"
        assert result["count"] == 0
