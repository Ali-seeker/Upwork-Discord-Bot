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
    "freelancexchain",
    "seemerce",
    "tasklada",
    "indeelancer",
    "hourspent",
    "freelancermap",
    "20pila",
    "soyfreelancer",
    "zeerk",
    "microworkers",
    "seoclerks",
    "kolabtree",
    "cadcrowd",
    "designcrowd",
    "99designs",
    "legiit",
    "workchest",
    "solidgigs",
]

_LAST_ROOT_CONFIG_HASH = None
HASH_FILE_PATH = os.path.join(ROOT_DIR, ".root_config_hash")


def get_persisted_root_config_hash() -> str:
    """Reads persisted SHA-256 hash of root config.json from disk."""
    if os.path.exists(HASH_FILE_PATH):
        try:
            with open(HASH_FILE_PATH, "r", encoding="utf-8") as f:
                return f.read().strip()
        except Exception:
            return ""
    return ""


def set_persisted_root_config_hash(h: str) -> None:
    """Persists SHA-256 hash of root config.json to disk."""
    try:
        with open(HASH_FILE_PATH, "w", encoding="utf-8") as f:
            f.write(h.strip())
    except Exception:
        pass


def generate_platform_url(platform: str, query: str) -> str:
    """Generates standard search URL for a given platform and query."""
    platform_clean = platform.strip().lower()
    encoded = urllib.parse.quote_plus(query)
    slug = re.sub(r"[^a-zA-Z0-9]+", "-", query.lower()).strip("-")
    if platform_clean == "upwork":
        return f"https://www.upwork.com/nx/search/jobs/?q={encoded}&sort=recency"
    elif platform_clean == "guru":
        return f"https://www.guru.com/d/jobs/?q={encoded}"
    elif platform_clean == "freelancer":
        return f"https://www.freelancer.com/jobs/?keyword={encoded}"
    elif platform_clean == "peopleperhour":
        return f"https://www.peopleperhour.com/freelance-{slug}-jobs?sort=latest"
    elif platform_clean == "truelancer":
        return f"https://www.truelancer.com/freelance-jobs?q={encoded}"
    elif platform_clean == "facebook":
        return ""
    elif platform_clean == "99freelas":
        return f"https://www.99freelas.com.br/projects?q={encoded}"
    elif platform_clean == "threads":
        return f"https://www.threads.net/search?q={encoded}&serp_type=default&filter=recent"
    elif platform_clean == "workana":
        return f"https://www.workana.com/jobs?query={encoded}&format=json"
    elif platform_clean == "zinnhub":
        return f"https://zinnhub.com/projects/?q={encoded}"
    elif platform_clean == "devoffer":
        return f"https://www.devoffer.org/marketplace?search={encoded}"
    elif platform_clean == "iworkfreelancer":
        return f"https://www.iworkfreelancer.com/jobs?q={encoded}"
    elif platform_clean == "freelancexchain":
        return f"https://www.freelancexchain.works/projects?q={encoded}"
    elif platform_clean == "seemerce":
        return f"https://seemerce.com/projects/?s={encoded}"
    elif platform_clean == "tasklada":
        return f"https://www.tasklada.com/jobs?q={encoded}"
    elif platform_clean == "indeelancer":
        return f"https://www.indeelancer.com/find-work?q={encoded}"
    elif platform_clean == "hourspent":
        return f"https://hourspent.com/marketplace?search={encoded}"
    elif platform_clean == "freelancermap":
        return f"https://www.freelancermap.com/projects?query={encoded}"
    elif platform_clean == "soyfreelancer":
        return f"https://www.soyfreelancer.com/proyectos-freelance?q={encoded}"
    elif platform_clean == "zeerk":
        return f"https://zeerk.com/search-requests/?term={encoded}"
    elif platform_clean == "microworkers":
        return f"https://www.microworkers.com/jobs.php"
    elif platform_clean == "seoclerks":
        return f"https://www.seoclerks.com/want?s={encoded}"
    elif platform_clean == "kolabtree":
        return f"https://www.kolabtree.com/projects?search={encoded}"
    elif platform_clean == "cadcrowd":
        return f"https://www.cadcrowd.com/jobs/search?keyword={encoded}"
    elif platform_clean == "designcrowd":
        return f"https://www.designcrowd.com/jobs?q={encoded}"
    elif platform_clean in ("99designs", "designs99"):
        return f"https://99designs.com/contests/search?search={encoded}"
    elif platform_clean == "legiit":
        return f"https://legiit.com/job"
    elif platform_clean == "workchest":
        return "https://workchest.com/online-jobs"
    elif platform_clean == "solidgigs":
        return f"https://solidgigs.com/freelance-jobs/{slug}/" if slug else "https://solidgigs.com/freelance-jobs/software/"
    return ""


def merge_platform_queries(existing_queries: list, new_root_queries: list, platform: str = "") -> list:
    """
    Preserves custom platform-specific queries while ensuring root queries are included.
    Prevents overwriting custom keywords added directly to individual platform configs.
    """
    merged = []
    seen = set()

    # 1. Include root queries
    for nq in new_root_queries:
        q_norm = str(nq.get("query", "")).strip().lower()
        if q_norm:
            merged.append(nq)
            seen.add(q_norm)

    # 2. Preserve custom platform queries that were already added
    if isinstance(existing_queries, list):
        for eq in existing_queries:
            if isinstance(eq, dict):
                q_norm = str(eq.get("query", "")).strip().lower()
                if q_norm and q_norm not in seen:
                    item = dict(eq)
                    if platform and "url" not in item:
                        u = generate_platform_url(platform, item.get("query", ""))
                        if u:
                            item["url"] = u
                    merged.append(item)
                    seen.add(q_norm)
            elif isinstance(eq, str):
                q_norm = eq.strip().lower()
                if q_norm and q_norm not in seen:
                    item = {"query": eq.strip(), "label": eq.strip().title()}
                    if platform:
                        u = generate_platform_url(platform, eq.strip())
                        if u:
                            item["url"] = u
                    merged.append(item)
                    seen.add(q_norm)

    return merged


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

    results = []
    for item in items_to_process:
        q = item["query"]
        lbl = item["label"]
        entry = {"query": q, "label": lbl}
        url = generate_platform_url(platform, q)
        if url:
            entry["url"] = url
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
    persisted_hash = get_persisted_root_config_hash()

    if not force:
        if _LAST_ROOT_CONFIG_HASH and current_hash == _LAST_ROOT_CONFIG_HASH:
            return {"status": "unchanged", "updated_platforms": []}
        if persisted_hash and current_hash == persisted_hash:
            _LAST_ROOT_CONFIG_HASH = current_hash
            return {"status": "unchanged", "updated_platforms": []}

    root_data = load_root_config()
    fetch_interval = root_data.get("fetch_interval", 600)
    jobs_per_page = root_data.get("jobs_per_page", 20)

    updated_platforms = []

    for platform in SUPPORTED_PLATFORMS:
        plat_dir = "designs99" if platform == "99designs" else platform
        plat_config_path = os.path.join(ROOT_DIR, plat_dir, "config.json")
        if not os.path.exists(plat_config_path):
            logger.warning(f"[CONFIG_SYNC] Platform config not found: {plat_config_path}")
            continue

        try:
            with open(plat_config_path, "r", encoding="utf-8") as f:
                plat_data = json.load(f)
        except Exception as e:
            logger.error(f"[CONFIG_SYNC] Failed to read {plat_config_path}: {e}")
            plat_data = {"channel_name": platform, "channel_id": ""}

        # Build platform-specific root queries and merge with existing custom queries
        root_queries = build_platform_queries(platform, root_data)
        existing_queries = plat_data.get("tracked_queries", [])
        merged_queries = merge_platform_queries(existing_queries, root_queries, platform=platform)

        # Update fields while preserving channel_name, channel_id, and custom settings
        plat_data["tracked_queries"] = merged_queries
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

    _LAST_ROOT_CONFIG_HASH = current_hash
    set_persisted_root_config_hash(current_hash)
    logger.info(
        f"🔄 [CONFIG_SYNC] Synchronized {len(updated_platforms)} platform configs (custom keywords preserved)"
    )
    return {"status": "success", "updated_platforms": updated_platforms}


def check_and_sync_if_modified() -> bool:
    """
    Checks if root config.json has been edited since last sync.
    If so, immediately syncs all platform configs.
    Returns True if an update was performed, False otherwise.
    """
    current_hash = get_root_config_hash()
    persisted_hash = get_persisted_root_config_hash()
    if current_hash != _LAST_ROOT_CONFIG_HASH or current_hash != persisted_hash:
        res = sync_all_platform_configs(force=True)
        return len(res.get("updated_platforms", [])) > 0
    return False
