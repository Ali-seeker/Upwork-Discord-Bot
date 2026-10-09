"""
designs99/scraper.py — Scraper for 99designs creative contests & projects.
"""

from curl_cffi import requests
from bs4 import BeautifulSoup
import re
import time
import random
from logger import get_logger

logger = get_logger(__name__)

PROXY_URL = "https://translate.google.com/website?sl=auto&tl=en&u=https://99designs.com/contests"

USER_AGENTS = [
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/123.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:125.0) Gecko/20100101 Firefox/125.0",
]

_FEED_CACHE: list[dict] = []
_FEED_CACHE_TIME: float = 0.0
FEED_CACHE_TTL: int = 240  # 4 minutes

HEADERS = {
    "User-Agent": USER_AGENTS[0],
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "en-US,en;q=0.9",
}


def _clean_text(text: str) -> str:
    if not text:
        return ""
    text = re.sub(r"\s+", " ", text)
    return text.strip()


def parse_contest_link(link) -> dict | None:
    """Parses a contest entry from a contest link and its container."""
    try:
        raw_url = link.get("href", "")
        id_m = re.search(r"-(\d+)(?:\?|$)", raw_url)
        if not id_m:
            return None
        job_id = id_m.group(1)

        # Canonicalize URL back to official 99designs.com
        clean_url = re.sub(r"https?://[a-zA-Z0-9\.\-]+translate\.goog", "https://99designs.com", raw_url)
        clean_url = clean_url.split("?")[0]
        if not clean_url.startswith("http"):
            clean_url = f"https://99designs.com{clean_url}"

        title = _clean_text(link.get_text())
        if not title or len(title) < 5:
            return None

        # Find card container
        card = link
        for _ in range(5):
            if card and card.parent and ("card" in str(card.parent.get("class")) or "item" in str(card.parent.get("class")) or "contest" in str(card.parent.get("class")) or len(card.parent.get_text()) > 150):
                card = card.parent
                break
            card = card.parent

        strings = [s for s in card.stripped_strings if s] if card else [title]

        budget = "Negotiable"
        category = "Design Contest"
        description = ""
        proposals_count = 0
        guaranteed = False

        for s in strings:
            lower = s.lower()
            if "$" in s or "usd" in lower or "package" in lower:
                if "purchased" in lower or "package" in lower or s.startswith("$") or s.startswith("US$"):
                    budget = s
            elif "design" in lower and any(char.isdigit() for char in s) and "no" not in lower:
                cnt_m = re.search(r"\d+", s)
                if cnt_m:
                    proposals_count = int(cnt_m.group(0))
            elif "guaranteed" in lower:
                guaranteed = True
            elif any(cat in lower for cat in ["logo", "web", "brand", "packaging", "book", "cover", "card", "illustration", "app"]):
                if len(s) < 35 and s != title:
                    category = s
            elif len(s) > 40 and s != title and "package" not in lower and "designs" not in lower and not description:
                description = s

        if not description:
            description = title

        return {
            "job_id": job_id,
            "title": title,
            "budget": budget,
            "category": category,
            "description": description,
            "proposals_count": proposals_count,
            "payment_verified": guaranteed,
            "url": clean_url,
            "skills": [category, "99designs Creative"],
            "experience_level": "Intermediate",
            "posted_date": "Active Contest",
        }
    except Exception as e:
        logger.debug(f"[99DESIGNS] Error parsing contest link: {e}")
        return None


def fetch_jobs(query: str = "") -> list[dict]:
    """
    Fetches open design contests from 99designs. Uses caching to prevent 429 rate limits.
    """
    global _FEED_CACHE, _FEED_CACHE_TIME

    now = time.time()
    parsed_jobs = []

    # Check if cached feed is still valid
    if _FEED_CACHE and (now - _FEED_CACHE_TIME) < FEED_CACHE_TTL:
        remaining = int(FEED_CACHE_TTL - (now - _FEED_CACHE_TIME))
        logger.info(f"[99DESIGNS] 📦 Serving {len(_FEED_CACHE)} active contests from cache ({remaining}s TTL remaining)")
        parsed_jobs = _FEED_CACHE
    else:
        logger.info(f"[99DESIGNS] 🌐 Fetching contests from 99designs feed...")
        r = None
        for attempt in range(1, 3):
            try:
                headers = dict(HEADERS)
                headers["User-Agent"] = random.choice(USER_AGENTS)
                r = requests.get(PROXY_URL, headers=headers, impersonate="chrome124", timeout=25)
                if r.status_code == 200:
                    break
                elif r.status_code == 429:
                    logger.warning(f"[99DESIGNS] ⚠️ 99designs feed returned HTTP 429. Backing off 5s (attempt {attempt}/2)...")
                    time.sleep(5)
            except Exception as e:
                logger.warning(f"[99DESIGNS] Fetch attempt {attempt} failed: {e}")
                time.sleep(2)

        if not r or r.status_code != 200:
            if _FEED_CACHE:
                logger.info(f"[99DESIGNS] ℹ️ Returning {len(_FEED_CACHE)} stale cached contests due to fetch failure.")
                parsed_jobs = _FEED_CACHE
            else:
                return []
        else:
            try:
                soup = BeautifulSoup(r.text, "html.parser")
                links = soup.find_all("a", href=re.compile(r"/contests/|/brief/"))
                extracted = []
                seen_ids = set()

                for l in links:
                    job = parse_contest_link(l)
                    if job and job["job_id"] not in seen_ids:
                        seen_ids.add(job["job_id"])
                        extracted.append(job)

                logger.info(f"[99DESIGNS] 📦 Extracted {len(extracted)} active contests from 99designs")
                _FEED_CACHE = extracted
                _FEED_CACHE_TIME = now
                parsed_jobs = extracted
            except Exception as e:
                logger.error(f"[99DESIGNS] ❌ Error parsing 99designs: {e}")
                if _FEED_CACHE:
                    parsed_jobs = _FEED_CACHE
                else:
                    return []

    if query and query.strip():
        q_clean = query.strip().lower()
        matching = [
            j for j in parsed_jobs
            if q_clean in j["title"].lower()
            or q_clean in j["description"].lower()
            or q_clean in j["category"].lower()
        ]
        if matching:
            return matching
        logger.info(f"[99DESIGNS] ℹ️ Zero exact hits for '{query}', falling back to {len(parsed_jobs)} active contests")

    return parsed_jobs
