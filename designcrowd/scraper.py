"""
designcrowd/scraper.py — High-speed scraper for DesignCrowd freelance design jobs.
"""

from curl_cffi import requests
from bs4 import BeautifulSoup
import re
from logger import get_logger

logger = get_logger(__name__)

BASE_URL = "https://www.designcrowd.com"
JOBS_URLS = [
    "https://www.designcrowd.com/jobs/open/corporateidentity/logo/",
    "https://www.designcrowd.com/jobs/open/graphicdesign/graphic/",
    "https://www.designcrowd.com/jobs/open/webdesign/web/",
]

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/110.0.0.0 Safari/537.36",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "en-US,en;q=0.9",
    "Referer": "https://www.designcrowd.com/jobs",
}


def _clean_text(text: str) -> str:
    if not text:
        return ""
    text = re.sub(r"\s+", " ", text)
    return text.strip()


def parse_project_card(card) -> dict | None:
    """Parses a single .project-card element from DesignCrowd."""
    try:
        link = card.find("a", href=re.compile(r"/jobs/job/\d+"))
        if not link:
            return None

        raw_url = link.get("href", "")
        job_url = raw_url if raw_url.startswith("http") else f"{BASE_URL}{raw_url}"

        id_m = re.search(r"/jobs/job/(\d+)", job_url)
        if not id_m:
            return None
        job_id = id_m.group(1)

        # Title
        title = ""
        # Look for title in link or headings
        headings = card.find_all(["h1", "h2", "h3", "h4", "a"])
        for h in headings:
            txt = _clean_text(h.get_text())
            if len(txt) > 10 and not any(skip in txt.lower() for skip in ["watchlist", "guaranteed", "featured", "login", "register"]):
                title = txt
                break
        if not title:
            title = _clean_text(link.get_text())

        if not title:
            return None

        # All strings
        strings = [s for s in card.stripped_strings if s and "watchlist" not in s.lower()]

        description = ""
        budget = "Negotiable"
        category = "Design Job"
        time_left = "Active"
        proposals_count = 0
        guaranteed = False

        for s in strings:
            lower = s.lower()
            if "us$" in lower or s.startswith("$") or "usd" in lower or re.search(r"^[A-Z]{2,3}\$\d+", s):
                budget = s
            elif "left" in lower or "day" in lower or "hour" in lower:
                time_left = s
            elif "design" in lower and any(char.isdigit() for char in s):
                cnt_m = re.search(r"\d+", s)
                if cnt_m:
                    proposals_count = int(cnt_m.group(0))
            elif "guaranteed" in lower:
                guaranteed = True
            elif "job" in lower and len(s) < 30:
                category = s
            elif len(s) > 40 and s != title and not description:
                description = s

        if not description:
            # Join paragraphs
            desc_div = card.select_one(".project-card__description")
            if desc_div:
                description = _clean_text(desc_div.get_text())
            else:
                description = title

        return {
            "job_id": job_id,
            "title": title,
            "budget": budget,
            "category": category,
            "description": description,
            "time_left": time_left,
            "proposals_count": proposals_count,
            "payment_verified": guaranteed,
            "url": job_url,
            "skills": [category, "Creative Design"],
            "experience_level": "Intermediate",
            "posted_date": time_left,
        }
    except Exception as e:
        logger.debug(f"[DESIGNCROWD] Error parsing project card: {e}")
        return None


def fetch_jobs(query: str = "") -> list[dict]:
    """
    Fetches open design jobs from DesignCrowd.
    """
    all_jobs = []
    seen_ids = set()

    for url in JOBS_URLS:
        try:
            logger.info(f"[DESIGNCROWD] 🌐 Fetching jobs from: {url}")
            r = requests.get(url, headers=HEADERS, impersonate="chrome110", timeout=15)
            if r.status_code != 200:
                continue

            soup = BeautifulSoup(r.text, "html.parser")
            cards = soup.select(".project-card")
            for c in cards:
                job = parse_project_card(c)
                if job and job["job_id"] not in seen_ids:
                    seen_ids.add(job["job_id"])
                    all_jobs.append(job)

            if len(all_jobs) >= 20:
                break
        except Exception as e:
            logger.warning(f"[DESIGNCROWD] ⚠️ Fetch error on {url}: {e}")

    logger.info(f"[DESIGNCROWD] 📦 Extracted {len(all_jobs)} open design jobs")

    if query and query.strip():
        q_clean = query.strip().lower()
        matching = [
            j for j in all_jobs
            if q_clean in j["title"].lower()
            or q_clean in j["description"].lower()
            or q_clean in j["category"].lower()
        ]
        if matching:
            return matching
        logger.info(f"[DESIGNCROWD] ℹ️ Zero exact hits for '{query}', falling back to {len(all_jobs)} active jobs")

    return all_jobs
