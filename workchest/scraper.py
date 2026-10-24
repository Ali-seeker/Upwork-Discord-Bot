"""
workchest/scraper.py — High-speed scraper for WorkChest online freelance jobs.
"""

from curl_cffi import requests
from bs4 import BeautifulSoup
import re
from logger import get_logger

logger = get_logger(__name__)

BASE_URL = "https://workchest.com"
JOBS_URL = "https://workchest.com/online-jobs"

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,*/*;q=0.8",
    "Accept-Language": "en-US,en;q=0.9",
    "Referer": "https://workchest.com/",
}


def _clean_text(text: str) -> str:
    if not text:
        return ""
    text = re.sub(r"\s+", " ", text)
    return text.strip()


def parse_job_card(card) -> dict | None:
    """Parses a job card from WorkChest online-jobs listing."""
    try:
        h3 = card.find("h3")
        if not h3:
            return None

        title = _clean_text(h3.text)
        # Clean any leading emoji artifact like ? We're Hiring
        title = re.sub(r"^[?\s]+", "", title).strip()

        link = card.find("a", href=re.compile(r"/job-detail/"))
        if not link:
            return None

        href = link.get("href", "")
        job_url = href if href.startswith("http") else f"{BASE_URL}{href}"

        id_m = re.search(r"/job-detail/([^/?#]+)", job_url)
        if not id_m:
            return None
        job_id = id_m.group(1)

        card_text = card.text

        # Extract posted date (e.g. 'Posted: 15 hrs ago')
        posted_m = re.search(r"Posted:\s*([^\n\t\r]+)", card_text)
        posted_date = _clean_text(posted_m.group(1)) if posted_m else "Recently"

        # Extract bids count (e.g. '1 bids', '0 bids')
        bids_m = re.search(r"(\d+)\s*bids", card_text, re.IGNORECASE)
        proposals_count = int(bids_m.group(1)) if bids_m else 0

        # Extract category (e.g. 'Category: Software Engineer')
        cat_m = re.search(r"Category:\s*([^\n\t\r]+)", card_text)
        category = _clean_text(cat_m.group(1)) if cat_m else "Freelance"

        # Extract budget if mentioned or default to standard
        budget_m = re.search(r"(\$\d+(?:\s*-\s*\$?\d+)?|\bPKR\s*[\d,]+|\bUSD\s*[\d,]+)", card_text)
        budget = budget_m.group(1) if budget_m else "Project / Fixed"

        # Description text
        paragraphs = card.find_all("p")
        desc_parts = [p.text.strip() for p in paragraphs if p.text.strip()]
        if desc_parts:
            desc = " ".join(desc_parts)
        else:
            # Strip title and metadata from card text
            desc = card_text.replace(h3.text, "").strip()
            desc = re.sub(r"Apply Now|Posted:.*?|Category:.*?", "", desc)

        description = _clean_text(desc)
        if not description or len(description) < 15:
            description = f"{title}. Category: {category}."

        return {
            "job_id": job_id,
            "title": title,
            "budget": budget,
            "client_name": "WorkChest Client",
            "description": description,
            "posted_date": posted_date,
            "proposals_count": proposals_count,
            "url": job_url,
            "payment_verified": True,
            "skills": [category] if category else ["Freelance"],
            "experience_level": "Intermediate",
            "platform": "workchest"
        }

    except Exception as e:
        logger.debug(f"[WORKCHEST] Failed parsing card: {e}")
        return None


_workchest_cooldown_until = 0.0


def fetch_jobs(query: str = "") -> list[dict]:
    """
    Fetches active online jobs from WorkChest.
    """
    global _workchest_cooldown_until
    import time

    now = time.time()
    if now < _workchest_cooldown_until:
        rem = int(_workchest_cooldown_until - now)
        logger.debug(f"[WORKCHEST] In Cloudflare cooldown ({rem}s remaining). Skipping fetch.")
        return []

    logger.info(f"[WORKCHEST] 🌐 Fetching jobs from {JOBS_URL}...")
    resp = None
    for attempt in range(2):
        try:
            r = requests.get(JOBS_URL, headers=HEADERS, impersonate="chrome124", timeout=35)
            if r.status_code == 200:
                resp = r
                break
            elif r.status_code == 403:
                _workchest_cooldown_until = time.time() + 300  # 5-minute cooldown
                logger.warning("[WORKCHEST] ⚠️ WorkChest returned HTTP 403 (Cloudflare challenge). Entering 5-minute quiet cooldown.")
                return []
            elif attempt == 0:
                time.sleep(2)
        except Exception as err:
            if attempt == 0:
                time.sleep(2)
            else:
                raise err

    if not resp or resp.status_code != 200:
        if resp and resp.status_code != 403:
            logger.warning(f"[WORKCHEST] ⚠️ WorkChest returned HTTP {resp.status_code}")
        return []

    try:
        r = resp
        soup = BeautifulSoup(r.text, "html.parser")
        h3_elements = soup.find_all("h3")
        parsed_jobs = []
        seen_ids = set()

        for h3 in h3_elements:
            card = h3.find_parent("div")
            if not card:
                continue
            job = parse_job_card(card)
            if job and job["job_id"] not in seen_ids:
                seen_ids.add(job["job_id"])
                parsed_jobs.append(job)

        logger.info(f"[WORKCHEST] 📦 Extracted {len(parsed_jobs)} jobs from WorkChest")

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
            logger.info(f"[WORKCHEST] ℹ️ Zero exact hits for '{query}', falling back to {len(parsed_jobs)} active jobs")

        return parsed_jobs

    except Exception as e:
        logger.error(f"[WORKCHEST] ❌ Error scraping WorkChest: {e}")
        return []
