"""
soyfreelancer/config.py — Configuration loader and query constants for the SoyFreelancer platform.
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
    logger.warning(f"Could not load soyfreelancer/config.json: {e}. Using defaults.")
    _config_data = {
        "channel_name": "soyfreelancer",
        "channel_id": "",
        "tracked_queries": [
            {
                "query": "automation",
                "label": "Automation",
            },
            {
                "query": "Python",
                "label": "Python",
            },
        ],
        "fetch_interval": 900,
        "jobs_per_page": 15,
    }

CHANNEL_NAME = _config_data.get("channel_name", "soyfreelancer")
CHANNEL_ID = _config_data.get("channel_id", "")
POLL_INTERVAL_SECONDS = _config_data.get("fetch_interval", 900)
JOBS_PER_PAGE = int(_config_data.get("jobs_per_page", os.getenv("SOYFREELANCER_JOBS_PER_PAGE", "15")))

raw_queries = _config_data.get("tracked_queries", [])
TRACKED_QUERIES = []
for entry in raw_queries:
    if isinstance(entry, str):
        encoded = urllib.parse.quote_plus(entry)
        url = f"https://www.soyfreelancer.com/trabajos-freelance?query={encoded}"
        TRACKED_QUERIES.append({"query": entry, "url": url, "label": entry})
    elif isinstance(entry, dict):
        query = entry.get("query", "")
        encoded = urllib.parse.quote_plus(query)
        url = entry.get("url") or f"https://www.soyfreelancer.com/trabajos-freelance?query={encoded}"
        label = entry.get("label", "")
        if not label:
            label = query.replace("-", " ").capitalize() if query else "All Projects"
        TRACKED_QUERIES.append({"query": query, "url": url, "label": label})

if not TRACKED_QUERIES:
    TRACKED_QUERIES = [
        {
            "query": "automation",
            "url": "https://www.soyfreelancer.com/trabajos-freelance?query=automation",
            "label": "Automation",
        }
    ]


def set_channel_id(new_id: str | int) -> None:
    """Updates the channel_id in soyfreelancer/config.json and the module global."""
    global CHANNEL_ID
    CHANNEL_ID = str(new_id)
    try:
        data = {}
        if os.path.exists(CONFIG_JSON_PATH):
            with open(CONFIG_JSON_PATH, "r", encoding="utf-8") as f:
                data = json.load(f)
        data["channel_id"] = str(new_id)
        with open(CONFIG_JSON_PATH, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=4)
        logger.info(f"[SOYFREELANCER] Updated channel_id in {CONFIG_JSON_PATH} to {new_id}")
    except Exception as e:
        logger.error(f"[SOYFREELANCER] Failed to persist channel_id to {CONFIG_JSON_PATH}: {e}")


def add_new_tracker(query: str, label: str = "") -> bool:
    """Adds a new query to tracked_queries in soyfreelancer/config.json."""
    try:
        data = {}
        if os.path.exists(CONFIG_JSON_PATH):
            with open(CONFIG_JSON_PATH, "r", encoding="utf-8") as f:
                data = json.load(f)
        t_queries = data.get("tracked_queries", [])
        clean_q = query.strip()
        clean_lbl = label.strip() or clean_q
        for t in t_queries:
            if isinstance(t, dict) and t.get("query", "").lower() == clean_q.lower():
                return False
        t_queries.append({"query": clean_q, "label": clean_lbl})
        data["tracked_queries"] = t_queries
        with open(CONFIG_JSON_PATH, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=4)
        return True
    except Exception as e:
        logger.error(f"[SOYFREELANCER] Failed to add tracker to {CONFIG_JSON_PATH}: {e}")
        return False


def remove_tracker_by_label(label: str) -> bool:
    """Removes a tracker query by its label or query text."""
    try:
        data = {}
        if os.path.exists(CONFIG_JSON_PATH):
            with open(CONFIG_JSON_PATH, "r", encoding="utf-8") as f:
                data = json.load(f)
        t_queries = data.get("tracked_queries", [])
        original_len = len(t_queries)
        clean = label.strip().lower()
        new_queries = [
            t for t in t_queries
            if (isinstance(t, dict) and t.get("label", "").lower() != clean and t.get("query", "").lower() != clean)
        ]
        if len(new_queries) == original_len:
            return False
        data["tracked_queries"] = new_queries
        with open(CONFIG_JSON_PATH, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=4)
        return True
    except Exception as e:
        logger.error(f"[SOYFREELANCER] Failed to remove tracker from {CONFIG_JSON_PATH}: {e}")
        return False
