"""
tasklada/scraper.py — Direct HTTP client and parser for TaskLada freelance jobs.
Queries TaskLada's Yo!Gigs search API via curl_cffi Chrome 124 TLS impersonation.
0 Selenium / 0 Headless Browser required.
"""

import re
import urllib.parse
from bs4 import BeautifulSoup
from curl_cffi import requests

from logger import get_logger

logger = get_logger(__name__)

BASE_URL = "https://www.tasklada.com"
JOBS_PAGE_URL = "https://www.tasklada.com/jobs"
SEARCH_API_URL = "https://www.tasklada.com/listing/search-listing"

# Baseline NGN to USD conversion rate (~1,600 NGN = $1 USD)
NGN_PER_USD = 1600.0


def format_naira_budget(budget_str: str) -> str:
    """
    Normalizes Nigerian Naira budget string and appends estimated USD equivalent.
    e.g. '₦80,000.00' -> '₦80,000.00 (~$50 USD)'
    """
    if not budget_str:
        return "Negotiable (NGN)"
    clean = budget_str.strip()
    digits = re.findall(r"\d[\d,]*", clean)
    if digits:
        try:
            num_val = float(digits[0].replace(",", ""))
            if num_val > 0:
                usd_approx = round(num_val / NGN_PER_USD)
                return f"{clean} (~${usd_approx} USD)"
        except Exception:
            pass
    return clean


class TaskLadaScraper:
    """Direct HTTP scraper for TaskLada job listings."""

    def __init__(self):
        self.session = requests.Session(impersonate="chrome124")
        self.headers = {
            "Accept": "application/json, text/javascript, */*; q=0.01",
            "Content-Type": "application/x-www-form-urlencoded; charset=UTF-8",
            "Referer": JOBS_PAGE_URL,
            "Origin": BASE_URL,
            "X-Requested-With": "XMLHttpRequest",
            "User-Agent": (
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/124.0.0.0 Safari/537.36"
            ),
        }
        self._initialized = False

    def _ensure_session(self):
        """Initializes session cookies by visiting the main /jobs portal."""
        if not self._initialized:
            try:
                self.session.get(JOBS_PAGE_URL, headers=self.headers, timeout=15)
                self._initialized = True
            except Exception as e:
                logger.debug(f"[TASKLADA] Session init warning: {e}")

    def fetch_jobs(self, query: str = "", limit: int = 15) -> list[dict]:
        """
        Fetches and parses job listings from TaskLada's search API.
        """
        self._ensure_session()
        clean_query = query.strip()
        jobs = []

        if clean_query and clean_query.lower() not in ("all", "jobs", "tasks"):
            logger.info(f"[TASKLADA] 🌐 Querying TaskLada for '{clean_query}'...")
            jobs = self._query_api(keyword=clean_query, limit=limit)

            # If search query returned 0 results, also fetch all jobs and filter locally
            if not jobs:
                logger.info(f"[TASKLADA] 🌐 Direct keyword query returned 0 jobs. Checking all jobs feed...")
                all_jobs = self._query_api(keyword="", limit=limit)
                q_lower = clean_query.lower()
                for j in all_jobs:
                    text_corpus = f"{j.get('title', '')} {j.get('description', '')} {j.get('skills', '')} {j.get('category', '')}".lower()
                    if q_lower in text_corpus:
                        jobs.append(j)
                if not jobs and all_jobs:
                    jobs = all_jobs[:limit]
        else:
            logger.info(f"[TASKLADA] 🌐 Fetching all latest TaskLada jobs...")
            jobs = self._query_api(keyword="", limit=limit)

        return jobs[:limit]

    def _query_api(self, keyword: str = "", limit: int = 15) -> list[dict]:
        """Executes POST request to /listing/search-listing endpoint."""
        encoded_kw = urllib.parse.quote_plus(keyword)
        payload = (
            f"keyword={encoded_kw}&locationsfilter=&speaksfilter=&skillsfilter=&softskillsfilter=&cat="
            f"&jt_fixed_rates=0&jt_biddable_rates=0&jt_biddable_rates=0&job_is_private=0&jt_price_to=0"
            f"&jt_price_from=0&jb_radius_to=0&jb_radius_from=0&pageno=1&pagesize={limit}&list_type=1"
            f"&dynamicfieldOptions=&sortByValue=0&ListingViewType=1&service_type=0&fOutMode=json&fIsAjax=1"
        )

        try:
            resp = self.session.post(SEARCH_API_URL, data=payload, headers=self.headers, timeout=15)
            if resp.status_code != 200:
                logger.warning(f"[TASKLADA] HTTP {resp.status_code} querying {SEARCH_API_URL}")
                return []

            data = resp.json()
            html_snippet = data.get("html", "")
            if not html_snippet:
                return []

            soup = BeautifulSoup(html_snippet, "html.parser")
            cards = soup.find_all("article", class_=lambda c: c and "job-article" in c)
            results = []
            for card in cards[:limit]:
                try:
                    job = self._parse_card(card)
                    if job:
                        results.append(job)
                except Exception as ex:
                    logger.debug(f"[TASKLADA] Error parsing job card: {ex}")

            return results
        except Exception as e:
            logger.error(f"[TASKLADA] Error querying search API: {e}")
            return []

    def _parse_card(self, card) -> dict | None:
        """Parses a single HTML job article card into standard dictionary format."""
        # 1. Title & URL
        title_el = card.find("a", class_="job-title")
        if not title_el:
            return None

        raw_title = title_el.get_text(strip=True).strip("()")
        raw_url = title_el.get("href", "").strip()
        if not raw_url:
            return None

        job_url = urllib.parse.urljoin(BASE_URL, raw_url)

        # 2. Unique Job ID (extract trailing ID from URL, e.g. -2)
        m = re.search(r"-(\d+)$", raw_url)
        job_id = f"tl-{m.group(1)}" if m else f"tl-{hash(raw_url) % 100000}"

        # 3. Category
        cat_el = card.find("span", class_="job-category")
        category = cat_el.get_text(strip=True) if cat_el else "General"

        # 4. Date Posted
        date_el = card.find("span", class_="job-date")
        posted_date = (
            date_el.find("strong").get_text(strip=True)
            if date_el and date_el.find("strong")
            else "Recently"
        )

        # 5. Description
        desc_el = card.find("div", class_="job-desc")
        description = desc_el.get_text(" ", strip=True) if desc_el else raw_title

        # 6. Skill Badges
        badges = [
            b.get_text(strip=True)
            for b in card.find_all("a", class_=lambda cl: cl and "badge" in cl)
        ]
        skills = ", ".join(badges) if badges else category

        # 7. Client Information
        author_el = card.find("a", class_="job-author__title")
        client_name = author_el.get_text(strip=True) if author_el else "TaskLada Client"

        location = "Nigeria"
        spent = "₦0.00"
        for st in card.find_all("div", class_="stats"):
            lbl = st.find("span", class_="stats__label")
            val = st.find("span", class_="stats__title")
            if lbl and "spent" in lbl.get_text().lower() and val:
                spent = val.get_text(strip=True)
            elif lbl and ("nigeria" in lbl.get_text().lower() or "location" in str(st).lower()):
                location = lbl.get_text(strip=True)

        # 8. Aside Specifications
        specs = {}
        for idx_div in card.find_all("div", class_="index"):
            cells = idx_div.find_all("span", class_="index__cell")
            if len(cells) == 2:
                lbl = cells[0].find("span", class_="label")
                k = lbl.get_text(strip=True) if lbl else cells[0].get_text(strip=True)
                v = cells[1].get_text(strip=True)
                specs[k] = v

        raw_budget = specs.get("Budget", "Negotiable")
        budget = format_naira_budget(raw_budget)
        proposals_str = specs.get("Proposals", "0")
        proposals_count = int(proposals_str) if proposals_str.isdigit() else 0
        job_type = specs.get("Job type", "Project")
        task_type = specs.get("Task type", "Biddable")
        deadline = specs.get("Send before", "Flexible")

        return {
            "job_id": job_id,
            "title": raw_title,
            "description": description,
            "budget": budget,
            "category": category,
            "skills": skills,
            "posted_time": posted_date,
            "deadline": deadline,
            "job_type": f"{job_type} ({task_type})",
            "url": job_url,
            "proposals_count": proposals_count,
            "payment_verified": True,
            "experience_level": "Intermediate",
            "client_name": client_name,
            "client_location": location,
            "client_spent": spent,
            "status": "Open",
        }
