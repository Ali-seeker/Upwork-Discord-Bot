"""
freelancermap/config.py — Configuration loader and query constants for the Freelancermap platform.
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
    logger.warning(f"Could not load freelancermap/config.json: {e}. Using defaults.")
    _config_data = {
        "channel_name": "freelancermap",
        "channel_id": "",
        "tracked_queries": [
            {
                "query": "automation",
                "url": "https://www.freelancermap.com/projects?query=automation",
                "label": "Automation",
            },
            {
                "query": "Python",
                "url": "https://www.freelancermap.com/projects?query=Python",
                "label": "Python",
            },
        ],
        "fetch_interval": 600,
        "jobs_per_page": 20,
    }

CHANNEL_NAME = _config_data.get("channel_name", "freelancermap")
CHANNEL_ID = _config_data.get("channel_id", "")
POLL_INTERVAL_SECONDS = _config_data.get("fetch_interval", 600)
JOBS_PER_PAGE = int(_config_data.get("jobs_per_page", os.getenv("FREELANCERMAP_JOBS_PER_PAGE", "20")))

raw_queries = _config_data.get("tracked_queries", [])
TRACKED_QUERIES = []
for entry in raw_queries:
    if isinstance(entry, str):
        encoded = urllib.parse.quote_plus(entry)
        url = f"https://www.freelancermap.com/projects?query={encoded}"
        TRACKED_QUERIES.append({"query": entry, "url": url, "label": entry})
    elif isinstance(entry, dict):
        query = entry.get("query", "")
        encoded = urllib.parse.quote_plus(query)
        url = entry.get("url") or f"https://www.freelancermap.com/projects?query={encoded}"
        label = entry.get("label", "")
        if not label:
            label = query or "Freelancermap Projects"
        TRACKED_QUERIES.append({"query": query, "url": url, "label": label})


def add_new_tracker(label: str, query: str):
    """Dynamically registers a search query into freelancermap/config.json."""
    encoded = urllib.parse.quote_plus(query)
    url = f"https://www.freelancermap.com/projects?query={encoded}"
    new_entry = {"query": query, "url": url, "label": label}
    TRACKED_QUERIES.append(new_entry)

    with open(CONFIG_JSON_PATH, "r", encoding="utf-8") as f:
        data = json.load(f)

    data.setdefault("tracked_queries", []).append(new_entry)

    with open(CONFIG_JSON_PATH, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=4)
    logger.info(f"[FREELANCERMAP] Tracker added: {label} ({query})")


def remove_tracker_by_label(label: str) -> bool:
    """Removes a tracker by label from freelancermap/config.json."""
    global TRACKED_QUERIES
    original_len = len(TRACKED_QUERIES)
    TRACKED_QUERIES = [q for q in TRACKED_QUERIES if q["label"].lower() != label.lower()]

    with open(CONFIG_JSON_PATH, "r", encoding="utf-8") as f:
        data = json.load(f)

    data["tracked_queries"] = [
        q for q in data.get("tracked_queries", [])
        if (q.get("label", "") if isinstance(q, dict) else str(q)).lower() != label.lower()
    ]

    with open(CONFIG_JSON_PATH, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=4)

    return len(TRACKED_QUERIES) < original_len


def set_channel_id(new_channel_id: str):
    """Updates the resolved channel_id in freelancermap/config.json."""
    global CHANNEL_ID
    CHANNEL_ID = str(new_channel_id)
    with open(CONFIG_JSON_PATH, "r", encoding="utf-8") as f:
        data = json.load(f)
    data["channel_id"] = CHANNEL_ID
    with open(CONFIG_JSON_PATH, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=4)
    logger.info(f"[FREELANCERMAP] Updated channel_id in freelancermap/config.json to {CHANNEL_ID}")
