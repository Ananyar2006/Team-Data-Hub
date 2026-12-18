import pytest

from processing.transform import (
    clean_text,
    clean_number,
    format_date,
    transform_record
)


def test_clean_text():
    assert clean_text("  Hello   World  ") == "Hello World"


def test_html_entities():
    assert clean_text("Python &amp; AI") == "Python & AI"


def test_missing_text():
    assert clean_text(None) == ""


def test_missing_number():
    assert clean_number(None) == 0


def test_invalid_number():
    with pytest.raises(ValueError):
        clean_number("100")


def test_boolean_number():
    with pytest.raises(ValueError):
        clean_number(True)


def test_negative_score():
    assert clean_number(-15) == -15


def test_iso_date():
    assert format_date("2026-12-17T10:00:00Z") == (
        "2026-12-17T10:00:00+00:00"
    )


def test_unix_timestamp():
    assert format_date(0) == "1970-01-01T00:00:00+00:00"


def test_missing_date():
    assert format_date(None) is None


def test_github_transformation():
    record = {
        "id": 101,
        "full_name": "example/project",
        "description": "Python project",
        "language": "Python",
        "stargazers_count": 100,
        "forks_count": 20,
        "open_issues_count": 5
    }

    result = transform_record("github", record)

    assert result["title"] == "example/project"
    assert result["category"] == "Python"
    assert result["metrics"]["stars"] == 100
    assert result["metrics"]["forks"] == 20


def test_huggingface_transformation():
    record = {
        "id": "example/bert",
        "pipeline_tag": "text-classification",
        "downloads": 5000,
        "likes": 100
    }

    result = transform_record("huggingface", record)

    assert result["title"] == "example/bert"
    assert result["metrics"]["downloads"] == 5000
    assert result["metrics"]["likes"] == 100
    assert result["url"] == "https://huggingface.co/example/bert"


def test_stackexchange_transformation():
    record = {
        "question_id": 101,
        "title": "Python &amp; Pandas",
        "tags": ["python", "pandas"],
        "view_count": 500,
        "score": -2,
        "answer_count": 3
    }

    result = transform_record("stackexchange", record)

    assert result["title"] == "Python & Pandas"
    assert result["metrics"]["views"] == 500
    assert result["metrics"]["score"] == -2
    assert result["metrics"]["answers"] == 3


def test_missing_title():
    with pytest.raises(ValueError):
        transform_record("github", {})


def test_unknown_provider():
    with pytest.raises(ValueError):
        transform_record("unknown", {})


def test_invalid_record():
    with pytest.raises(ValueError):
        transform_record("github", [])


def test_invalid_tags():
    with pytest.raises(ValueError):
        transform_record(
            "stackexchange",
            {"title": "Python question", "tags": "python"}
        )


def test_original_record_unchanged():
    record = {
        "name": "example",
        "description": "  Sample project  "
    }

    original = record.copy()

    transform_record("github", record)

    assert record == original