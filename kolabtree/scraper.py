"""
kolabtree/scraper.py — High-speed scraper for Kolabtree scientific & technical consulting projects.
"""

from curl_cffi import requests
from bs4 import BeautifulSoup
import re
import time
from logger import get_logger

logger = get_logger(__name__)

BASE_URL = "https://www.kolabtree.com"
PROJECTS_URL = "https://www.kolabtree.com/projects"

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "en-US,en;q=0.9",
    "Referer": "https://www.kolabtree.com/",
}


def _clean_text(text: str) -> str:
    if not text:
        return ""
    text = re.sub(r"\s+", " ", text)
    return text.strip()


def parse_project_card(card) -> dict | None:
    """Parses a single .ProjectCard element from Kolabtree."""
    try:
        job_id = card.get("data-projectuuid", "").strip()
        if not job_id:
            # Try to find redirect url or button attribute
            btn = card.find(attrs={"data-projectuuid": True})
            if btn:
                job_id = btn.get("data-projectuuid", "").strip()

        # Title
        title_elem = card.select_one(".browse-title")
        title = _clean_text(title_elem.get_text()) if title_elem else ""

        if not title:
            # Fallback to modal title button
            flag_btn = card.find(attrs={"data-projecttitle": True})
            if flag_btn:
                title = _clean_text(flag_btn.get("data-projecttitle", ""))

        if not title:
            return None

        # Service / Category
        service_elem = card.select_one(".service-name")
        service_type = _clean_text(service_elem.get_text()) if service_elem else "Consulting"

        # Budget
        budget_elem = card.select_one(".budg-cur-text")
        budget_val = _clean_text(budget_elem.get_text()) if budget_elem else "Negotiable"
        fee_type_elem = card.select_one(".badge-info")
        fee_type = _clean_text(fee_type_elem.get_text()) if fee_type_elem else ""
        budget_str = f"{budget_val} ({fee_type})" if fee_type else budget_val

        # Text strings for structured fields
        card_text = card.get_text("\n", strip=True)

        # Description
        description = ""
        desc_match = re.search(r"Description:\s*\n(.*?)(?=\nPosted on:|\nRead more|\nHiring Timeline:|$)", card_text, re.DOTALL | re.IGNORECASE)
        if desc_match:
            description = _clean_text(desc_match.group(1))
        else:
            description = title

        # Posted on
        posted_date = ""
        posted_match = re.search(r"Posted on:\s*\n(.*?)(?=\nHiring Timeline:|\nService Type:|$)", card_text, re.IGNORECASE)
        if posted_match:
            posted_date = _clean_text(posted_match.group(1))

        # Hiring Timeline
        timeline = ""
        timeline_match = re.search(r"Hiring Timeline:\s*\n(.*?)(?=\nService Type:|\nTasks & Deliverables:|\nSubject area:|$)", card_text, re.IGNORECASE)
        if timeline_match:
            timeline = _clean_text(timeline_match.group(1))

        # Subject areas / Skills
        skills = []
        subject_match = re.search(r"Subject area:\s*\n(.*?)(?=\nView Details|$)", card_text, re.DOTALL | re.IGNORECASE)
        if subject_match:
            lines = [l.strip() for l in subject_match.group(1).split("\n") if l.strip() and "view details" not in l.lower()]
            skills.extend(lines)

        # Direct link
        redirect_tag = card.find(attrs={"data-redirecturl": True})
        if redirect_tag and redirect_tag.get("data-redirecturl"):
            direct_url = f"{BASE_URL}{redirect_tag.get('data-redirecturl')}"
        elif job_id:
            direct_url = f"{BASE_URL}/project/{job_id}"
        else:
            direct_url = PROJECTS_URL

        if not job_id:
            job_id = re.sub(r"[^a-zA-Z0-9]", "", title)[:32].lower()

        return {
            "job_id": job_id,
            "title": title,
            "service_type": service_type,
            "budget": budget_str,
            "description": description,
            "posted_date": posted_date or "Recently",
            "timeline": timeline,
            "skills": skills,
            "url": direct_url,
            "proposals_count": 0,
            "payment_verified": True,
            "experience_level": "Expert / PhD",
        }
    except Exception as e:
        logger.debug(f"[KOLABTREE] Error parsing project card: {e}")
        return None


def fetch_jobs(query: str = "") -> list[dict]:
    """
    Fetches active scientific, data science, and consulting projects from Kolabtree.
    """
    url = f"{PROJECTS_URL}?search={query}" if query else PROJECTS_URL
    logger.info(f"[KOLABTREE] 🌐 Fetching projects from: {url}")

    r = None
    for attempt in range(1, 3):
        try:
            r = requests.get(url, headers=HEADERS, impersonate="chrome124", timeout=35)
            if r.status_code == 200:
                break
            logger.warning(f"[KOLABTREE] ⚠️ Kolabtree responded with HTTP {r.status_code} (attempt {attempt}/2)")
        except Exception as e:
            if attempt == 1:
                logger.warning(f"[KOLABTREE] ⚠️ Request timed out or network glitch ({e}). Retrying in 2 seconds...")
                time.sleep(2)
            else:
                logger.error(f"[KOLABTREE] ❌ Error scraping Kolabtree after retry: {e}")
                return []

    if not r or r.status_code != 200:
        return []

    try:
        soup = BeautifulSoup(r.text, "html.parser")
        cards = soup.select(".ProjectCard")
        if not cards:
            # Fallback selector
            cards = soup.select(".kolabtree-frame")

        parsed_jobs = []
        for c in cards:
            job = parse_project_card(c)
            if job:
                parsed_jobs.append(job)

        logger.info(f"[KOLABTREE] 📦 Extracted {len(parsed_jobs)} raw projects from Kolabtree")

        # Filter by query if specified
        if query and query.strip():
            q_clean = query.strip().lower()
            matching_jobs = [
                j for j in parsed_jobs
                if q_clean in j["title"].lower()
                or q_clean in j["description"].lower()
                or q_clean in j["service_type"].lower()
                or any(q_clean in s.lower() for s in j.get("skills", []))
            ]
            if matching_jobs:
                return matching_jobs
            # Fallback: if narrow keyword yields 0, return parsed_jobs so channel stays active
            logger.info(f"[KOLABTREE] ℹ️ Zero exact hits for '{query}', falling back to {len(parsed_jobs)} active projects")

        return parsed_jobs

    except Exception as e:
        logger.error(f"[KOLABTREE] ❌ Error scraping Kolabtree: {e}")
        return []
