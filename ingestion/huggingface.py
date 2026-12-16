import os

import requests
from dotenv import load_dotenv

load_dotenv()

BASE_URL = "https://huggingface.co/api/models"
REQUEST_TIMEOUT = 20


def fetch_huggingface_models(search: str, limit: int = 10) -> list:
    """Fetch popular public AI models matching a search term."""

    if not isinstance(search, str):
        raise ValueError("Search term must be a string")

    search = search.strip()

    if not search or len(search) > 100:
        raise ValueError("Search term must contain 1 to 100 characters")

    if type(limit) is not int or not 1 <= limit <= 100:
        raise ValueError("Model limit must be between 1 and 100")

    params = {
        "search": search,
        "sort": "downloads",
        "direction": -1,
        "limit": limit,
        "full": "true"
    }

    headers = {
        "Accept": "application/json"
    }

    token = os.getenv("HUGGINGFACE_TOKEN")

    if token:
        headers["Authorization"] = f"Bearer {token}"

    response = requests.get(
        BASE_URL,
        params=params,
        headers=headers,
        timeout=REQUEST_TIMEOUT
    )

    response.raise_for_status()
    data = response.json()

    if not isinstance(data, list):
        raise ValueError("Unexpected response from Hugging Face")

    if any(not isinstance(model, dict) for model in data):
        raise ValueError("Invalid model records received")

    # Keep the original records for raw data storage.
    return data
