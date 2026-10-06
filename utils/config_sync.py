"""
utils/config_sync.py — Centralized configuration synchronization engine.

Reads root config.json and automatically propagates the global searching keyword(s)
and polling settings to all 10 platform config.json files:
- upwork/config.json
- guru/config.json
- freelancer/config.json
- peopleperhour/config.json
- truelancer/config.json
- facebook/config.json
- 99freelas/config.json
- threads/config.json
- workana/config.json
- zinnhub/config.json

Preserves all platform-specific channels (channel_name, channel_id) and custom settings.
"""

import os
import re
import json
import hashlib
import urllib.parse
from logger import get_logger

logger = get_logger(__name__)

ROOT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
ROOT_CONFIG_PATH = os.path.join(ROOT_DIR, "config.json")

SUPPORTED_PLATFORMS = [
    "upwork",
    "guru",
    "freelancer",
    "peopleperhour",
    "truelancer",
    "facebook",
    "99freelas",
    "threads",
    "workana",
    "zinnhub",
    "devoffer",
    "iworkfreelancer",
]

_LAST_ROOT_CONFIG_HASH = None


def get_default_root_config() -> dict:
    """Returns the default root configuration."""
    return {
        "search_keyword": "automation",
        "search_label": "Automation",
        "tracked_queries": [
            {
                "query": "automation",
                "label": "Automation"
            }
        ],
        "fetch_interval": 600,
        "jobs_per_page": 20
    }


def load_root_config() -> dict:
    """
    Loads root config.json. If it does not exist, creates it with defaults.
    """
    if not os.path.exists(ROOT_CONFIG_PATH):
        logger.info(f"Creating default root config at {ROOT_CONFIG_PATH}")
        data = get_default_root_config()
        save_root_config(data)
        return data

    try:
        with open(ROOT_CONFIG_PATH, "r", encoding="utf-8") as f:
            data = json.load(f)
            return data
    except Exception as e:
        logger.error(f"Error reading root config.json: {e}. Using defaults.")
        return get_default_root_config()


def save_root_config(data: dict) -> None:
    """Persists data to root config.json."""
    try:
        with open(ROOT_CONFIG_PATH, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=4)
        logger.info(f"Saved root config.json with keyword: '{data.get('search_keyword', '')}'")
    except Exception as e:
        logger.error(f"Failed to save root config.json: {e}")


def get_root_config_hash() -> str:
    """Computes SHA-256 hash of root config.json to detect modifications."""
    if not os.path.exists(ROOT_CONFIG_PATH):
        return ""
    try:
        with open(ROOT_CONFIG_PATH, "rb") as f:
            return hashlib.sha256(f.read()).hexdigest()
    except Exception:
        return ""


def build_platform_queries(platform: str, root_data: dict) -> list[dict]:
    """
    Constructs the platform-appropriate tracked_queries array from root config.
    Supports either 'search_keyword' (string) or 'tracked_queries' (list).
    """
    queries_input = root_data.get("tracked_queries")
    keyword_input = root_data.get("search_keyword")
    label_input = root_data.get("search_label")

    items_to_process = []
    if queries_input and isinstance(queries_input, list) and len(queries_input) > 0:
        for item in queries_input:
            if isinstance(item, str) and item.strip():
                items_to_process.append({"query": item.strip(), "label": item.strip().title()})
            elif isinstance(item, dict) and item.get("query"):
                q = str(item.get("query", "")).strip()
                lbl = str(item.get("label", "")).strip() or q.title()
                items_to_process.append({"query": q, "label": lbl})
    elif keyword_input:
        q = str(keyword_input).strip()
        lbl = str(label_input).strip() if label_input else q.title()
        if q:
            items_to_process.append({"query": q, "label": lbl})

    if not items_to_process:
        items_to_process.append({"query": "automation", "label": "Automation"})

    platform_clean = platform.strip().lower()
    results = []

    for item in items_to_process:
        q = item["query"]
        lbl = item["label"]
        encoded = urllib.parse.quote_plus(q)
        slug = re.sub(r"[^a-zA-Z0-9]+", "-", q.lower()).strip("-")

        entry = {"query": q, "label": lbl}

        if platform_clean == "upwork":
            entry["url"] = f"https://www.upwork.com/nx/search/jobs/?q={encoded}&sort=recency"
        elif platform_clean == "guru":
            entry["url"] = f"https://www.guru.com/d/jobs/?q={encoded}"
        elif platform_clean == "freelancer":
            entry["url"] = f"https://www.freelancer.com/jobs/?keyword={encoded}"
        elif platform_clean == "peopleperhour":
            entry["url"] = f"https://www.peopleperhour.com/freelance-{slug}-jobs?sort=latest"
        elif platform_clean == "truelancer":
            entry["url"] = f"https://www.truelancer.com/freelance-jobs?q={encoded}"
        elif platform_clean == "facebook":
            # Facebook uses query directly in notification & Relay scrapers
            pass
        elif platform_clean == "99freelas":
            entry["url"] = f"https://www.99freelas.com.br/projects?q={encoded}"
        elif platform_clean == "threads":
            entry["url"] = f"https://www.threads.net/search?q={encoded}&serp_type=default&filter=recent"
        elif platform_clean == "workana":
            entry["url"] = f"https://www.workana.com/jobs?query={encoded}&format=json"
        elif platform_clean == "zinnhub":
            entry["url"] = f"https://zinnhub.com/projects/?q={encoded}"
        elif platform_clean == "devoffer":
            entry["url"] = f"https://www.devoffer.org/marketplace?search={encoded}"
        elif platform_clean == "iworkfreelancer":
            entry["url"] = f"https://www.iworkfreelancer.com/jobs?q={encoded}"

        results.append(entry)

    return results


def sync_all_platform_configs(force: bool = False) -> dict:
    """
    Reads root config.json and updates each platform's config.json.
    Preserves channel_name, channel_id, and platform-specific settings.
    Returns summary dict of actions taken.
    """
    global _LAST_ROOT_CONFIG_HASH

    current_hash = get_root_config_hash()
    if not force and _LAST_ROOT_CONFIG_HASH and current_hash == _LAST_ROOT_CONFIG_HASH:
        return {"status": "unchanged", "updated_platforms": []}

    root_data = load_root_config()
    fetch_interval = root_data.get("fetch_interval", 600)
    jobs_per_page = root_data.get("jobs_per_page", 20)

    updated_platforms = []

    for platform in SUPPORTED_PLATFORMS:
        plat_config_path = os.path.join(ROOT_DIR, platform, "config.json")
        if not os.path.exists(plat_config_path):
            logger.warning(f"[CONFIG_SYNC] Platform config not found: {plat_config_path}")
            continue

        try:
            with open(plat_config_path, "r", encoding="utf-8") as f:
                plat_data = json.load(f)
        except Exception as e:
            logger.error(f"[CONFIG_SYNC] Failed to read {plat_config_path}: {e}")
            plat_data = {"channel_name": platform, "channel_id": ""}

        # Build platform-specific queries
        new_queries = build_platform_queries(platform, root_data)

        # Update fields while preserving channel_name, channel_id, and custom settings
        plat_data["tracked_queries"] = new_queries
        if "fetch_interval" in plat_data:
            plat_data["fetch_interval"] = fetch_interval
        if "jobs_per_page" in plat_data:
            plat_data["jobs_per_page"] = jobs_per_page

        try:
            with open(plat_config_path, "w", encoding="utf-8") as f:
                json.dump(plat_data, f, indent=4)
            updated_platforms.append(platform)
        except Exception as e:
            logger.error(f"[CONFIG_SYNC] Failed to write {plat_config_path}: {e}")

    _LAST_ROOT_CONFIG_HASH = get_root_config_hash()
    logger.info(
        f"🔄 [CONFIG_SYNC] Synchronized {len(updated_platforms)} platform configs from root config.json"
    )
    return {"status": "success", "updated_platforms": updated_platforms}


def check_and_sync_if_modified() -> bool:
    """
    Checks if root config.json has been edited since last sync.
    If so, immediately syncs all platform configs.
    Returns True if an update was performed, False otherwise.
    """
    current_hash = get_root_config_hash()
    if current_hash != _LAST_ROOT_CONFIG_HASH:
        res = sync_all_platform_configs(force=True)
        return len(res.get("updated_platforms", [])) > 0
    return False
