"""
solidgigs/scraper.py — High-speed scraper for SolidGigs freelance jobs.
"""

from curl_cffi import requests
from bs4 import BeautifulSoup
import hashlib
import re
from logger import get_logger

logger = get_logger(__name__)

BASE_URL = "https://solidgigs.com"
DEFAULT_CATEGORY = "software"

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,*/*;q=0.8",
    "Accept-Language": "en-US,en;q=0.9",
    "Referer": "https://solidgigs.com/",
}

VALID_CATEGORIES = [
    "software", "web-design", "copywriting", "seo", "digital-marketing",
    "graphic-design", "data-analysis", "data-entry", "social-media",
    "content-marketing", "email-marketing", "editing", "video-editing",
    "virtual-assistant", "project-management", "ux", "mobile-app"
]


def _clean_text(text: str) -> str:
    if not text:
        return ""
    text = re.sub(r"\s+", " ", text)
    return text.strip()


def _resolve_category(query: str) -> str:
    q = query.strip().lower().replace(" ", "-")
    for cat in VALID_CATEGORIES:
        if cat in q or q in cat:
            return cat
    return DEFAULT_CATEGORY


def parse_job_tile(tile, category: str) -> dict | None:
    """Parses a job card from SolidGigs freelance-job-tile."""
    try:
        h2 = tile.find("h2")
        if not h2:
            return None
        title = _clean_text(h2.text)

        # Pay rate
        pay_p = tile.find("p", class_="job-pay-rate")
        budget = _clean_text(pay_p.text) if pay_p else "Competitive Hourly/Project"

        # Country / Location
        country_p = tile.find("p", class_="job-country")
        location = _clean_text(country_p.text) if country_p else "Remote / Global"

        # Pay type
        pay_type_p = tile.find("p", class_="job-pay-type")
        pay_type = _clean_text(pay_type_p.text) if pay_type_p else "Contract"

        # Description
        desc_p = tile.find("p", class_="job-description")
        description = _clean_text(desc_p.text) if desc_p else f"{title} opportunity via SolidGigs."

        # Categories / skills
        cat_p = tile.find("p", class_="job-categories")
        skills = []
        if cat_p:
            skills = [_clean_text(span.text) for span in cat_p.find_all("span") if span.text.strip()]
        if not skills:
            skills = [category.title()]

        # Generate stable job ID
        hash_seed = f"solidgigs:{title}:{location}:{budget}:{description[:40]}"
        job_id = hashlib.sha256(hash_seed.encode("utf-8")).hexdigest()[:16]

        job_url = f"{BASE_URL}/freelance-jobs/{category}/"

        return {
            "job_id": job_id,
            "title": title,
            "budget": budget,
            "client_name": location,
            "description": description,
            "posted_date": "Recently",
            "proposals_count": 0,
            "url": job_url,
            "payment_verified": True,
            "skills": skills,
            "experience_level": "Intermediate",
            "platform": "solidgigs"
        }

    except Exception as e:
        logger.debug(f"[SOLIDGIGS] Error parsing tile: {e}")
        return None


def fetch_jobs(query: str = "") -> list[dict]:
    """
    Fetches curated freelance jobs from SolidGigs for given category/query.
    """
    category = _resolve_category(query)
    target_url = f"{BASE_URL}/freelance-jobs/{category}/"
    logger.info(f"[SOLIDGIGS] 🌐 Fetching jobs from {target_url}...")

    import time
    resp = None
    for attempt in range(2):
        try:
            r = requests.get(target_url, headers=HEADERS, impersonate="chrome124", timeout=35)
            if r.status_code == 200:
                resp = r
                break
            elif attempt == 0:
                time.sleep(2)
        except Exception as err:
            if attempt == 0:
                time.sleep(2)
            else:
                raise err

    if not resp or resp.status_code != 200:
        logger.warning(f"[SOLIDGIGS] ⚠️ SolidGigs returned HTTP {resp.status_code if resp else 'no response'} for {category}")
        if category != DEFAULT_CATEGORY:
            return fetch_jobs(DEFAULT_CATEGORY)
        return []

    try:
        r = resp
        soup = BeautifulSoup(r.text, "html.parser")
        tiles = soup.find_all("div", class_="freelance-job-tile")
        parsed_jobs = []
        seen_ids = set()

        for t in tiles:
            job = parse_job_tile(t, category)
            if job and job["job_id"] not in seen_ids:
                seen_ids.add(job["job_id"])
                parsed_jobs.append(job)

        logger.info(f"[SOLIDGIGS] 📦 Extracted {len(parsed_jobs)} jobs from SolidGigs ({category})")

        if query and query.strip() and query.lower() != category:
            q_clean = query.strip().lower()
            matching = [
                j for j in parsed_jobs
                if q_clean in j["title"].lower()
                or q_clean in j["description"].lower()
                or any(q_clean in s.lower() for s in j.get("skills", []))
            ]
            if matching:
                return matching
            logger.info(f"[SOLIDGIGS] ℹ️ Zero exact text hits for '{query}', falling back to {len(parsed_jobs)} active category jobs")

        return parsed_jobs

    except Exception as e:
        logger.error(f"[SOLIDGIGS] ❌ Error scraping SolidGigs: {e}")
        return []
