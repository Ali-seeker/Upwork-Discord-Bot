"""
cadcrowd/scraper.py — High-speed scraper for Cad Crowd CAD drafting, 3D design, & engineering jobs.
"""

from curl_cffi import requests
from bs4 import BeautifulSoup
import re
from logger import get_logger

logger = get_logger(__name__)

BASE_URL = "https://www.cadcrowd.com"
SEARCH_URL = "https://www.cadcrowd.com/jobs/search"

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "en-US,en;q=0.9",
    "Referer": "https://www.cadcrowd.com/jobs",
}


def _clean_text(text: str) -> str:
    if not text:
        return ""
    text = re.sub(r"\s+", " ", text)
    return text.strip()


def parse_job_item(item) -> dict | None:
    """Parses a single .job-search-job-item element from Cad Crowd."""
    try:
        # Title and URL
        title_tag = item.find("a", href=re.compile(r"/job/\d+"))
        if not title_tag:
            return None

        raw_url = title_tag.get("href", "")
        if raw_url.startswith("http"):
            job_url = raw_url
        else:
            job_url = f"{BASE_URL}{raw_url}"

        title = _clean_text(title_tag.get_text())
        if not title:
            return None

        # Extract Job ID
        id_match = re.search(r"/job/(\d+)", job_url)
        job_id = id_match.group(1) if id_match else re.sub(r"[^a-zA-Z0-9]", "", title)[:24]

        # Collect strings in the card
        strings = [s for s in item.stripped_strings if s and s != "Report this Job"]

        budget = "Negotiable"
        experience_level = "Intermediate"
        work_type = "Remote"
        duration = ""
        posted_date = "Recently"
        description_lines = []
        skills = []
        applicants_count = 0
        payment_verified = False
        client_country = ""
        client_spend = ""

        # Parse structured values from strings
        for s in strings:
            lower = s.lower()
            if "spent" in lower and "$" in s:
                client_spend = s
            elif ("fixed-rate" in lower or "hourly" in lower or s.startswith("$") or "budget" in lower) and "spent" not in lower:
                budget = s
            elif any(exp in lower for exp in ["intermediate", "entry level", "expert", "junior", "senior"]):
                experience_level = s
            elif any(d in lower for d in ["month", "week", "ongoing", "day", "less than"]):
                duration = s
            elif any(t in lower for t in ["ago", "yesterday", "today", "hour", "minute"]):
                posted_date = s
            elif lower.startswith("applicants:") or lower.startswith("proposals:"):
                cnt_m = re.search(r"\d+", s)
                if cnt_m:
                    applicants_count = int(cnt_m.group(0))
            elif "payment verified" in lower:
                payment_verified = True
            elif "payment unverified" in lower:
                payment_verified = False
            elif any(tag in lower for tag in ["cad", "drafting", "design", "3d", "rendering", "modeling", "services", "solidworks", "inventor", "revit", "architectural"]):
                if len(s) < 45 and s not in skills and s != title and "spent" not in lower:
                    skills.append(s)
            elif lower in ["remote", "part-time", "full-time", "contract"]:
                work_type = s

        # Description extraction: find text block in jobs-search-job-description
        desc_div = item.select_one(".jobs-search-job-description")
        if desc_div:
            # Drop title and known chips
            paragraphs = desc_div.find_all(["p", "div"])
            for p in paragraphs:
                txt = _clean_text(p.get_text())
                if len(txt) > 30 and txt not in description_lines and title not in txt:
                    description_lines.append(txt)

        if description_lines:
            description = "\n\n".join(description_lines)
        else:
            # Fallback to items in strings that look like description sentences
            long_strings = [s for s in strings if len(s) > 35 and s != title and "applicants:" not in s.lower()]
            description = "\n\n".join(long_strings[:2]) if long_strings else title

        # Country extraction (often near end before search score)
        for s in reversed(strings):
            if "score:" in s.lower() or "spent" in s.lower() or "payment" in s.lower() or "applicants" in s.lower():
                continue
            if len(s) < 30 and not any(tag in s.lower() for tag in ["cad", "design", "3d", "drafting"]):
                client_country = s
                break

        return {
            "job_id": job_id,
            "title": title,
            "budget": budget,
            "url": job_url,
            "description": description or title,
            "experience_level": experience_level,
            "work_type": work_type,
            "duration": duration or "Flexible",
            "posted_date": posted_date,
            "skills": skills,
            "proposals_count": applicants_count,
            "payment_verified": payment_verified,
            "client_country": client_country or "Remote / International",
            "client_spend": client_spend,
        }
    except Exception as e:
        logger.debug(f"[CADCROWD] Error parsing job item: {e}")
        return None


def fetch_jobs(query: str = "") -> list[dict]:
    """
    Fetches active jobs from Cad Crowd.
    """
    url = f"{SEARCH_URL}?keyword={query}" if query else SEARCH_URL
    logger.info(f"[CADCROWD] 🌐 Fetching jobs from: {url}")

    import time
    resp = None
    for attempt in range(2):
        try:
            r = requests.get(url, headers=HEADERS, impersonate="chrome124", timeout=35)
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
        logger.warning(f"[CADCROWD] ⚠️ Cad Crowd responded with HTTP {resp.status_code if resp else 'no response'}")
        return []

    try:
        r = resp
        soup = BeautifulSoup(r.text, "html.parser")
        items = soup.select(".job-search-job-item")
        if not items:
            items = soup.select(".jobs-search-job-description")

        parsed_jobs = []
        for item in items:
            job = parse_job_item(item)
            if job:
                parsed_jobs.append(job)

        logger.info(f"[CADCROWD] 📦 Extracted {len(parsed_jobs)} jobs from Cad Crowd")

        if query and query.strip():
            q_clean = query.strip().lower()
            matching_jobs = [
                j for j in parsed_jobs
                if q_clean in j["title"].lower()
                or q_clean in j["description"].lower()
                or any(q_clean in s.lower() for s in j.get("skills", []))
            ]
            if matching_jobs:
                return matching_jobs
            logger.info(f"[CADCROWD] ℹ️ Zero exact hits for '{query}', falling back to {len(parsed_jobs)} latest active jobs")

        return parsed_jobs

    except Exception as e:
        logger.error(f"[CADCROWD] ❌ Error scraping Cad Crowd: {e}")
        return []
