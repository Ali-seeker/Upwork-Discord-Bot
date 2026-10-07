import json
import os
from logger import get_logger

logger = get_logger(__name__)

CONFIG_PATH = os.path.join(os.path.dirname(__file__), "config.json")


def load_config() -> dict:
    if not os.path.exists(CONFIG_PATH):
        logger.error(f"[KOLABTREE] Config file not found at {CONFIG_PATH}")
        return {"channel_name": "kolabtree", "channel_id": "", "tracked_queries": [], "fetch_interval": 900}
    try:
        with open(CONFIG_PATH, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception as e:
        logger.error(f"[KOLABTREE] Error loading config: {e}")
        return {"channel_name": "kolabtree", "channel_id": "", "tracked_queries": [], "fetch_interval": 900}


def save_config(config_data: dict) -> bool:
    try:
        with open(CONFIG_PATH, "w", encoding="utf-8") as f:
            json.dump(config_data, f, indent=4)
        return True
    except Exception as e:
        logger.error(f"[KOLABTREE] Error saving config: {e}")
        return False


def get_channel_id() -> str:
    config = load_config()
    return config.get("channel_id", "")


def set_channel_id(channel_id: str) -> bool:
    config = load_config()
    config["channel_id"] = str(channel_id)
    return save_config(config)


def get_tracked_queries() -> list[dict]:
    config = load_config()
    return config.get("tracked_queries", [])


def add_tracked_query(query: str, label: str = "") -> bool:
    config = load_config()
    queries = config.get("tracked_queries", [])
    label = label or query
    for q in queries:
        if q.get("query", "").lower() == query.lower():
            logger.info(f"[KOLABTREE] Query '{query}' already exists.")
            return False
    queries.append({
        "query": query,
        "label": label,
        "url": f"https://www.kolabtree.com/projects?search={query}"
    })
    config["tracked_queries"] = queries
    return save_config(config)


def remove_tracked_query(query: str) -> bool:
    config = load_config()
    queries = config.get("tracked_queries", [])
    initial_len = len(queries)
    queries = [q for q in queries if q.get("query", "").lower() != query.lower() and q.get("label", "").lower() != query.lower()]
    if len(queries) == initial_len:
        logger.info(f"[KOLABTREE] Query '{query}' not found.")
        return False
    config["tracked_queries"] = queries
    return save_config(config)
