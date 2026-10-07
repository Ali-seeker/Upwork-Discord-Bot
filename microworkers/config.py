"""
microworkers/config.py — Configuration loader and query tracking manager for Microworkers.
"""

import json
import os
from logger import get_logger

logger = get_logger(__name__)

CONFIG_PATH = os.path.join(os.path.dirname(__file__), "config.json")


def load_config() -> dict:
    if os.path.exists(CONFIG_PATH):
        try:
            with open(CONFIG_PATH, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception as e:
            logger.error(f"[MICROWORKERS] Failed to load config.json: {e}")
    return {
        "channel_name": "microworkers",
        "channel_id": "",
        "tracked_queries": [
            {"query": "automation", "label": "Automation"},
            {"query": "Python", "label": "Python"},
        ],
        "fetch_interval": 900,
        "jobs_per_page": 15,
    }


def save_config(config: dict) -> None:
    try:
        with open(CONFIG_PATH, "w", encoding="utf-8") as f:
            json.dump(config, f, indent=4)
    except Exception as e:
        logger.error(f"[MICROWORKERS] Failed to save config.json: {e}")


_config = load_config()

CHANNEL_NAME = _config.get("channel_name", "microworkers")
CHANNEL_ID = _config.get("channel_id", "")
TRACKED_QUERIES = _config.get("tracked_queries", [])
POLL_INTERVAL_SECONDS = _config.get("fetch_interval", 900)
JOBS_PER_PAGE = _config.get("jobs_per_page", 15)


def set_channel_id(channel_id: str) -> None:
    global CHANNEL_ID
    CHANNEL_ID = str(channel_id)
    cfg = load_config()
    cfg["channel_id"] = CHANNEL_ID
    save_config(cfg)
    logger.info(f"[MICROWORKERS] Updated channel_id in {CONFIG_PATH} to {CHANNEL_ID}")


def add_tracked_query(query: str, label: str = "") -> bool:
    global TRACKED_QUERIES
    cfg = load_config()
    queries = cfg.get("tracked_queries", [])
    clean_query = query.strip()
    clean_label = label.strip() or clean_query

    for q in queries:
        if q.get("query", "").lower() == clean_query.lower():
            return False

    queries.append({"query": clean_query, "label": clean_label})
    cfg["tracked_queries"] = queries
    save_config(cfg)
    TRACKED_QUERIES = queries
    logger.info(f"[MICROWORKERS] Added tracked query '{clean_query}' ({clean_label})")
    return True


def remove_tracked_query(query: str) -> bool:
    global TRACKED_QUERIES
    cfg = load_config()
    queries = cfg.get("tracked_queries", [])
    clean_query = query.strip().lower()

    initial_len = len(queries)
    queries = [q for q in queries if q.get("query", "").lower() != clean_query]

    if len(queries) < initial_len:
        cfg["tracked_queries"] = queries
        save_config(cfg)
        TRACKED_QUERIES = queries
        logger.info(f"[MICROWORKERS] Removed tracked query '{query}'")
        return True
    return False
