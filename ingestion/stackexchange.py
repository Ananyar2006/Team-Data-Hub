import os
import re
import time
import logging

import requests
from dotenv import load_dotenv

load_dotenv()

BASE_URL = "https://api.stackexchange.com/2.3/questions"
REQUEST_TIMEOUT = 20

logger = logging.getLogger(__name__)


def fetch_stackexchange_questions(tag: str, limit: int = 10) -> list:
    """Fetch recent Stack Overflow questions for a technology tag."""

    if not isinstance(tag, str):
        raise ValueError("Tag must be a string")

    tag = tag.strip().lower()

    if not re.fullmatch(r"[a-z0-9.+#-]{1,35}", tag):
        raise ValueError("Invalid technology tag")

    if type(limit) is not int or not 1 <= limit <= 100:
        raise ValueError("Question limit must be between 1 and 100")

    params = {
        "site": "stackoverflow",
        "tagged": tag,
        "sort": "creation",
        "order": "desc",
        "pagesize": limit
    }

    api_key = os.getenv("STACKEXCHANGE_KEY")

    if api_key:
        params["key"] = api_key

    response = requests.get(
        BASE_URL,
        params=params,
        timeout=REQUEST_TIMEOUT
    )

    response.raise_for_status()
    data = response.json()

    if not isinstance(data, dict):
        raise ValueError("Unexpected response from Stack Exchange")

    if "error_id" in data:
        raise ValueError("Stack Exchange returned an API error")

    backoff = data.get("backoff", 0)

    if type(backoff) is int and backoff > 0:
        logger.warning("Stack Exchange requested a temporary pause")
        time.sleep(backoff)

    logger.info(
        "Stack Exchange quota remaining: %s",
        data.get("quota_remaining", "Unknown")
    )

    questions = data.get("items")

    if not isinstance(questions, list):
        raise ValueError("Invalid question response")

    if any(not isinstance(question, dict) for question in questions):
        raise ValueError("Invalid question records received")

    return questions
