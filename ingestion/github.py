
import os
import re

import requests
from dotenv import load_dotenv

load_dotenv()

BASE_URL = "https://api.github.com"
REQUEST_TIMEOUT = 20


def fetch_github_repositories(owner: str, limit: int = 10) -> list:
    """Fetch recently updated public repositories for a GitHub account."""

    if not isinstance(owner, str):
        raise ValueError("GitHub account must be a string")

    owner = owner.strip()

    if not re.fullmatch(r"[A-Za-z0-9]+(?:-[A-Za-z0-9]+)*", owner) or len(owner) > 39:
        raise ValueError("Invalid GitHub account name")

    if type(limit) is not int or not 1 <= limit <= 100:
        raise ValueError("Repository limit must be between 1 and 100")

    url = f"{BASE_URL}/users/{owner}/repos"

    params = {
        "per_page": limit,
        "sort": "updated",
        "direction": "desc",
        "type": "owner"
    }

    headers = {
        "Accept": "application/vnd.github+json"
    }

    token = os.getenv("GITHUB_TOKEN")

    if token:
        headers["Authorization"] = f"Bearer {token}"

    response = requests.get(
        url,
        params=params,
        headers=headers,
        timeout=REQUEST_TIMEOUT
    )

    response.raise_for_status()
    data = response.json()

    if not isinstance(data, list):
        raise ValueError("Unexpected response from GitHub")

    if any(not isinstance(repo, dict) for repo in data):
        raise ValueError("Invalid repository records received")

    # Preserve the original records for raw data storage.
    return data
