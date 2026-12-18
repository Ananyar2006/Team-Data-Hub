from datetime import datetime, timezone
from html import unescape

def clean_text(value):
    if value is None:
        return ""

    return " ".join(unescape(str(value)).split())


def clean_number(value):
    if value is None:
        return 0

    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError("Invalid numeric value")

    return value


def format_date(value):
    if value is None or value == "":
        return None

    if isinstance(value, (int, float)):
        return datetime.fromtimestamp(
            value, tz=timezone.utc
        ).isoformat()

    date = datetime.fromisoformat(
        value.replace("Z", "+00:00")
    )

    if date.tzinfo is None:
        date = date.replace(tzinfo=timezone.utc)

    return date.astimezone(timezone.utc).isoformat()


def transform_github(record):
    return {
        "provider": "github",
        "title": clean_text(
            record.get("full_name") or record.get("name")
        ),
        "description": clean_text(record.get("description")),
        "category": clean_text(record.get("language")),
        "url": clean_text(record.get("html_url")),
        "activity_at": format_date(record.get("updated_at")),
        "metrics": {
            "stars": clean_number(record.get("stargazers_count")),
            "forks": clean_number(record.get("forks_count")),
            "open_issues": clean_number(
                record.get("open_issues_count")
            )
        }
    }


def transform_huggingface(record):
    model_id = clean_text(
        record.get("id") or record.get("modelId")
    )

    return {
        "provider": "huggingface",
        "title": model_id,
        "description": "",
        "category": clean_text(record.get("pipeline_tag")),
        "url": f"https://huggingface.co/{model_id}",
        "activity_at": format_date(record.get("lastModified")),
        "metrics": {
            "downloads": clean_number(record.get("downloads")),
            "likes": clean_number(record.get("likes"))
        },
        "library": clean_text(record.get("library_name"))
    }


def transform_stackexchange(record):
    tags = record.get("tags") or []

    if not isinstance(tags, list):
        raise ValueError("Invalid question tags")

    return {
        "provider": "stackexchange",
        "title": clean_text(record.get("title")),
        "description": "",
        "category": ", ".join(clean_text(tag) for tag in tags),
        "url": clean_text(record.get("link")),
        "activity_at": format_date(record.get("creation_date")),
        "metrics": {
            "views": clean_number(record.get("view_count")),
            "score": clean_number(record.get("score")),
            "answers": clean_number(record.get("answer_count"))
        },
        "tags": tags
    }


def transform_record(provider, record):
    if not isinstance(record, dict):
        raise ValueError("Record must be a JSON object")

    transformers = {
        "github": transform_github,
        "huggingface": transform_huggingface,
        "stackexchange": transform_stackexchange
    }

    if provider not in transformers:
        raise ValueError("Unsupported provider")

    summary = transformers[provider](record)

    if not summary["title"]:
        raise ValueError("Record title is missing")

    return summary