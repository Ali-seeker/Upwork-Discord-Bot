"""
designs99/scraper.py — Scraper for 99designs creative contests & projects.
"""

from curl_cffi import requests
from bs4 import BeautifulSoup
import re
from logger import get_logger

logger = get_logger(__name__)

PROXY_URL = "https://translate.google.com/website?sl=auto&tl=en&u=https://99designs.com/contests"

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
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
    Fetches open design contests from 99designs.
    """
    logger.info(f"[99DESIGNS] 🌐 Fetching contests from 99designs feed...")
    try:
        r = requests.get(PROXY_URL, headers=HEADERS, impersonate="chrome124", timeout=20)
        if r.status_code != 200:
            logger.warning(f"[99DESIGNS] ⚠️ 99designs feed returned HTTP {r.status_code}")
            return []

        soup = BeautifulSoup(r.text, "html.parser")
        links = soup.find_all("a", href=re.compile(r"/contests/|/brief/"))
        parsed_jobs = []
        seen_ids = set()

        for l in links:
            job = parse_contest_link(l)
            if job and job["job_id"] not in seen_ids:
                seen_ids.add(job["job_id"])
                parsed_jobs.append(job)

        logger.info(f"[99DESIGNS] 📦 Extracted {len(parsed_jobs)} active contests from 99designs")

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

    except Exception as e:
        logger.error(f"[99DESIGNS] ❌ Error scraping 99designs: {e}")
        return []
