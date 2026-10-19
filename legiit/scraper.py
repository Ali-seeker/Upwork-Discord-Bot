"""
legiit/scraper.py — High-speed scraper for Legiit freelance jobs and buyer requests.
"""

from curl_cffi import requests
from bs4 import BeautifulSoup
import re
from logger import get_logger

logger = get_logger(__name__)

BASE_URL = "https://legiit.com"
JOBS_URL = "https://legiit.com/job"

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "en-US,en;q=0.9",
    "Referer": "https://legiit.com/",
}


def _clean_text(text: str) -> str:
    if not text:
        return ""
    text = re.sub(r"\s+", " ", text)
    return text.strip()


def parse_job_container(link) -> dict | None:
    """Parses a job item from its detail link on Legiit."""
    try:
        raw_url = link.get("href", "")
        job_url = raw_url if raw_url.startswith("http") else f"{BASE_URL}{raw_url}"

        slug_m = re.search(r"/show/job_detail/([^/?#]+)", job_url)
        if not slug_m:
            return None
        job_id = slug_m.group(1)

        # Find card container
        card = link
        for _ in range(6):
            if card and card.parent:
                card = card.parent
                if "row" in str(card.get("class")) or "col" in str(card.get("class")) or "item" in str(card.get("class")):
                    break

        strings = [s for s in card.stripped_strings if s and "see more" not in s.lower()] if card else []

        title = ""
        description = ""
        budget = "Negotiable"
        client_name = "Legiit Buyer"
        posted_date = "Recently"
        bids_count = 0

        # Title: usually the first substantive string or heading
        for s in strings:
            if len(s) > 15 and not title and not s.startswith("$") and "bid" not in s.lower():
                title = s
            elif title and len(s) > 20 and not description and not s.startswith("$") and "bid" not in s.lower() and "ago" not in s.lower():
                description = s
            elif "$" in s or "usd" in s.lower():
                budget = s
            elif "ago" in s.lower() or "today" in s.lower() or "yesterday" in s.lower():
                posted_date = s
            elif "bid" in s.lower():
                cnt_m = re.search(r"\d+", s)
                if cnt_m:
                    bids_count = int(cnt_m.group(0))
            elif "expires in" in s.lower():
                pass
            elif not client_name or client_name == "Legiit Buyer":
                if len(s) < 30 and not any(k in s.lower() for k in ["$", "bid", "ago", "day", "hour", "more"]):
                    client_name = s

        if not title:
            title = _clean_text(link.get_text()) or job_id.replace("-", " ").title()

        if not description:
            description = title

        return {
            "job_id": job_id,
            "title": title,
            "budget": budget,
            "client_name": client_name,
            "description": description,
            "posted_date": posted_date,
            "proposals_count": bids_count,
            "url": job_url,
            "payment_verified": True,
            "skills": ["Digital Marketing", "SEO / Web Services"],
            "experience_level": "Intermediate",
        }
    except Exception as e:
        logger.debug(f"[LEGIIT] Error parsing job: {e}")
        return None


def fetch_jobs(query: str = "") -> list[dict]:
    """
    Fetches open buyer requests / jobs from Legiit.
    """
    logger.info(f"[LEGIIT] 🌐 Fetching jobs from {JOBS_URL}...")
    import time
    resp = None
    for attempt in range(2):
        try:
            r = requests.get(JOBS_URL, headers=HEADERS, impersonate="chrome124", timeout=30)
            if r.status_code == 200:
                resp = r
                break
            elif r.status_code != 200 and attempt == 0:
                time.sleep(2)
        except Exception as err:
            if attempt == 0:
                time.sleep(2)
            else:
                raise err

    if not resp or resp.status_code != 200:
        logger.warning(f"[LEGIIT] ⚠️ Legiit returned HTTP {resp.status_code if resp else 'no response'}")
        return []

    try:
        r = resp
        soup = BeautifulSoup(r.text, "html.parser")
        links = soup.find_all("a", href=re.compile(r"/show/job_detail/"))
        parsed_jobs = []
        seen_ids = set()

        for l in links:
            job = parse_job_container(l)
            if job and job["job_id"] not in seen_ids:
                seen_ids.add(job["job_id"])
                parsed_jobs.append(job)

        logger.info(f"[LEGIIT] 📦 Extracted {len(parsed_jobs)} jobs from Legiit")

        if query and query.strip():
            q_clean = query.strip().lower()
            matching = [
                j for j in parsed_jobs
                if q_clean in j["title"].lower()
                or q_clean in j["description"].lower()
                or any(q_clean in s.lower() for s in j.get("skills", []))
            ]
            if matching:
                return matching
            logger.info(f"[LEGIIT] ℹ️ Zero exact hits for '{query}', falling back to {len(parsed_jobs)} active jobs")

        return parsed_jobs

    except Exception as e:
        logger.error(f"[LEGIIT] ❌ Error scraping Legiit: {e}")
        return []
