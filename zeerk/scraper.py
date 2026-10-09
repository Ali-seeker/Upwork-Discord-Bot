"""
zeerk/scraper.py — Scraper and data extractor for Zeerk buyer requests.
Extracts project requests from zeerk.com/search-requests/ and zeerk.com/all-requests/.
"""

import re
import requests
from bs4 import BeautifulSoup
from curl_cffi import requests as cureq

from logger import get_logger

logger = get_logger(__name__)


class ZeerkScraper:
    """Client for fetching and normalizing buyer project requests from Zeerk."""

    def __init__(self, timeout: int = 30):
        self.timeout = timeout
        self.headers = {
            "User-Agent": (
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"
            ),
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,*/*;q=0.8",
            "Accept-Language": "en-US,en;q=0.9",
        }

    def _get_page(self, url: str) -> str:
        """Performs HTTP request with curl_cffi Chrome 124 and requests fallback."""
        try:
            r = cureq.get(
                url,
                headers=self.headers,
                impersonate="chrome124",
                timeout=self.timeout,
            )
            if r.status_code == 200:
                return r.text
            elif r.status_code == 520:
                logger.info(f"[ZEERK] ℹ️ Origin server returned transient HTTP 520 for {url}. Attempting fallback...")
            else:
                logger.warning(f"[ZEERK] ⚠️ HTTP {r.status_code} from {url}")
        except Exception as e:
            logger.debug(f"[ZEERK] curl_cffi error for {url}: {e}. Trying fallback requests...")

        try:
            r = requests.get(url, headers=self.headers, timeout=self.timeout)
            if r.status_code == 200:
                return r.text
            elif r.status_code == 520:
                logger.info(f"[ZEERK] ℹ️ Fallback requests also received transient HTTP 520 for {url}.")
        except Exception as e2:
            logger.debug(f"[ZEERK] Fallback request error for {url}: {e2}")

        return ""

    def fetch_jobs(self, query: str = "", limit: int = 15) -> list[dict]:
        """
        Fetches buyer requests from Zeerk matching the query.
        Returns a list of normalized job dictionaries.
        """
        clean_q = (query or "").strip().lower()
        if clean_q in ("all", "*", "any", "all requests"):
            clean_q = ""
        jobs: list[dict] = []
        seen_ids: set[str] = set()

        # Step 1: Query search-requests if specific query is provided
        if clean_q:
            search_url = f"https://zeerk.com/search-requests/?term={clean_q}"
            logger.info(f"[ZEERK] 🌐 Querying search-requests endpoint: '{clean_q}'")
            html = self._get_page(search_url)
            if html:
                parsed = self._parse_requests_page(html)
                for j in parsed:
                    if j["job_id"] not in seen_ids:
                        seen_ids.add(j["job_id"])
                        jobs.append(j)

        # Step 2: Query all-requests feed
        logger.info(f"[ZEERK] 🌐 Querying all-requests feed...")
        html_all = self._get_page("https://zeerk.com/all-requests/")
        if html_all:
            parsed_all = self._parse_requests_page(html_all)
            for j in parsed_all:
                if j["job_id"] in seen_ids:
                    continue

                # If query active, filter client-side by keyword in title/desc/category
                if clean_q:
                    haystack = f"{j['title']} {j['description']} {j['category']}".lower()
                    if clean_q not in haystack:
                        continue

                seen_ids.add(j["job_id"])
                jobs.append(j)

        logger.info(f"[ZEERK] 📥 Total parsed buyer requests matching '{query}': {len(jobs)}")
        return jobs[:limit]

    def fetch_full_description(self, url: str) -> str:
        """Fetches full untruncated project brief from the request detail page."""
        if not url or not url.startswith("http"):
            return ""
        try:
            html = self._get_page(url)
            if html:
                soup = BeautifulSoup(html, "html.parser")
                elem = soup.select_one(".request-description, .single-request-description, .entry-content")
                if elem:
                    return elem.get_text(separator="\n", strip=True)
        except Exception as e:
            logger.debug(f"[ZEERK] Failed to fetch full description from {url}: {e}")
        return ""

    def _parse_requests_page(self, html: str) -> list[dict]:
        """Parses request cards from an HTML page."""
        soup = BeautifulSoup(html, "html.parser")
        cards = soup.select(".ui.card.generic-card, [class*='js-request-item-content']")
        results = []

        for card in cards:
            job = self._parse_card(card)
            if job:
                results.append(job)

        return results

    def _parse_card(self, card) -> dict | None:
        """Extracts and normalizes project data from a single .generic-card."""
        classes = card.get("class", [])

        # Extract Job ID
        job_id = ""
        for c in classes:
            if "js-request-item-content-" in c:
                job_id = c.replace("js-request-item-content-", "").strip()
                break

        # Title & URL
        req_link = card.find("a", href=re.compile(r"https://zeerk\.com/request/"))
        if not req_link:
            return None

        url = req_link.get("href", "").strip()
        title = req_link.get_text(strip=True)

        if not job_id:
            slug_match = re.search(r"/request/[^/]+/([^/]+)/?", url)
            job_id = slug_match.group(1) if slug_match else url

        # User / Client name
        user_link = card.find("a", href=re.compile(r"/user/([^/]+)/?"))
        client_name = "Zeerk Buyer"
        if user_link:
            m_user = re.search(r"/user/([^/]+)/?", user_link.get("href", ""))
            if m_user:
                client_name = m_user.group(1).strip()
            elif user_link.get_text(strip=True):
                client_name = user_link.get_text(strip=True)

        # Text snippet for date, budget, and description
        card_text = card.get_text(separator=" | ", strip=True)
        parts = [p.strip() for p in card_text.split("|") if p.strip()]

        # Extract Posted Date
        posted_date = "Recently"
        for p in parts:
            if re.search(r"(?:January|February|March|April|May|June|July|August|September|October|November|December)\s+\d{1,2},\s+\d{4}", p, re.I):
                posted_date = p
                break

        # Extract Budget
        budget_str = "Negotiable"
        for idx, p in enumerate(parts):
            if "budget:" in p.lower():
                if idx + 1 < len(parts):
                    budget_str = parts[idx + 1].strip()
                break
            elif "usd" in p.lower() or "$" in p:
                budget_str = p
                break

        # Extract Categories
        cat_links = card.find_all("a", href=re.compile(r"request-categories/"))
        categories = [c.get_text(strip=True) for c in cat_links if c.get_text(strip=True)]
        cat_str = ", ".join(categories) if categories else "General Freelance"

        # Basic description from card
        desc = title
        desc_p = card.select_one(".request-description, .description, p")
        if desc_p:
            d_text = desc_p.get_text(strip=True)
            if len(d_text) > len(desc):
                desc = d_text

        return {
            "job_id": str(job_id),
            "title": title,
            "description": desc,
            "budget": budget_str,
            "client_name": client_name,
            "client_location": "Global (Zeerk)",
            "category": cat_str,
            "posted_time": posted_date,
            "relative_posted": posted_date,
            "url": url,
            "payment_verified": True,
            "experience_level": "Intermediate",
            "proposals_count": 0,
        }
