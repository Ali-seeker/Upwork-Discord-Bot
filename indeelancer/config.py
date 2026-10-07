"""
indeelancer/config.py — Configuration loader and query constants for the Indeelancer platform.
"""

import os
import json
import urllib.parse
from dotenv import load_dotenv

from logger import get_logger

logger = get_logger(__name__)

ROOT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
load_dotenv(dotenv_path=os.path.join(ROOT_DIR, ".env"))

CONFIG_JSON_PATH = os.path.join(os.path.dirname(__file__), "config.json")

try:
    with open(CONFIG_JSON_PATH, "r", encoding="utf-8") as f:
        _config_data = json.load(f)
except Exception as e:
    logger.warning(f"Could not load indeelancer/config.json: {e}. Using defaults.")
    _config_data = {
        "channel_name": "indeelancer",
        "channel_id": "",
        "tracked_queries": [
            {
                "query": "automation",
                "url": "https://www.indeelancer.com/find-work?search=automation",
                "label": "Automation",
            },
            {
                "query": "Python",
                "url": "https://www.indeelancer.com/find-work?search=Python",
                "label": "Python",
            },
        ],
        "fetch_interval": 600,
        "jobs_per_page": 15,
    }

CHANNEL_NAME = _config_data.get("channel_name", "indeelancer")
CHANNEL_ID = _config_data.get("channel_id", "")
POLL_INTERVAL_SECONDS = _config_data.get("fetch_interval", 600)
JOBS_PER_PAGE = int(_config_data.get("jobs_per_page", os.getenv("INDEELANCER_JOBS_PER_PAGE", "15")))

raw_queries = _config_data.get("tracked_queries", [])
TRACKED_QUERIES = []
for entry in raw_queries:
    if isinstance(entry, str):
        encoded = urllib.parse.quote_plus(entry)
        url = f"https://www.indeelancer.com/find-work?search={encoded}"
        TRACKED_QUERIES.append({"query": entry, "url": url, "label": entry})
    elif isinstance(entry, dict):
        query = entry.get("query", "")
        url = entry.get("url", "")
        label = entry.get("label", "")
        if not query and url:
            parsed = urllib.parse.urlparse(url)
            qs = urllib.parse.parse_qs(parsed.query)
            query = qs.get("search", [""])[0] or qs.get("q", [""])[0]
        if not url and query:
            encoded = urllib.parse.quote_plus(query)
            url = f"https://www.indeelancer.com/find-work?search={encoded}"
        if not label:
            label = query or "Indeelancer Briefs"
        TRACKED_QUERIES.append({"query": query, "url": url, "label": label})


def save_config(channel_id: str | None = None, tracked_queries: list | None = None) -> None:
    """Persists updated configuration back to indeelancer/config.json."""
    if channel_id is not None:
        _config_data["channel_id"] = str(channel_id)
    if tracked_queries is not None:
        _config_data["tracked_queries"] = tracked_queries

    try:
        with open(CONFIG_JSON_PATH, "w", encoding="utf-8") as f:
            json.dump(_config_data, f, indent=4)
        logger.info("Saved updated indeelancer/config.json")
    except Exception as e:
        logger.error(f"Failed to save indeelancer/config.json: {e}")


def set_channel_id(channel_id: int | str) -> None:
    """Updates the dedicated Indeelancer channel ID in memory and in config.json."""
    global CHANNEL_ID
    CHANNEL_ID = str(channel_id)
    save_config(channel_id=CHANNEL_ID)


def add_new_tracker(query: str, label: str) -> None:
    """Adds a new search query tracker to Indeelancer configuration."""
    global TRACKED_QUERIES
    for existing in TRACKED_QUERIES:
        if existing["label"].lower() == label.lower():
            raise ValueError(f"A tracker with label '{label}' already exists.")

    encoded = urllib.parse.quote_plus(query)
    url = f"https://www.indeelancer.com/find-work?search={encoded}"
    new_entry = {"query": query, "url": url, "label": label}
    TRACKED_QUERIES.append(new_entry)
    save_config(tracked_queries=TRACKED_QUERIES)


def remove_tracker_by_label(label: str) -> bool:
    """Removes a search tracker by its label."""
    global TRACKED_QUERIES
    initial_len = len(TRACKED_QUERIES)
    TRACKED_QUERIES = [q for q in TRACKED_QUERIES if q["label"].lower() != label.lower()]
    if len(TRACKED_QUERIES) < initial_len:
        save_config(tracked_queries=TRACKED_QUERIES)
        return True
    return False
