"""
seoclerks/scraper.py — Scraper and data extractor for SEOClerks buyer requests & custom jobs.
Extracts project requests from seoclerks.com/want and seoclerks.com/job/category/*.
"""

import re
import urllib.parse
from bs4 import BeautifulSoup
from curl_cffi import requests as cureq
import requests

from logger import get_logger

logger = get_logger(__name__)

BASE_URL = "https://www.seoclerks.com"
WANT_URL = "https://www.seoclerks.com/want"
PROGRAMMING_URL = "https://www.seoclerks.com/job/category/Programming"


class SEOClerksScraper:
    """Client for fetching and normalizing buyer project requests from SEOClerks."""

    def __init__(self, timeout: int = 15):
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
        """Performs HTTP request with curl_cffi Chrome 124 TLS and requests fallback."""
        try:
            r = cureq.get(
                url,
                headers=self.headers,
                impersonate="chrome124",
                timeout=self.timeout,
            )
            if r.status_code == 200:
                return r.text
            logger.warning(f"[SEOCLERKS] ⚠️ HTTP {r.status_code} from {url}")
        except Exception as e:
            logger.debug(f"[SEOCLERKS] curl_cffi error for {url}: {e}. Trying fallback requests...")

        try:
            r = requests.get(url, headers=self.headers, timeout=self.timeout)
            if r.status_code == 200:
                return r.text
        except Exception as e2:
            logger.error(f"[SEOCLERKS] ❌ Fallback request error for {url}: {e2}")

        return ""

    def fetch_jobs(self, query: str = "", limit: int = 15) -> list[dict]:
        """
        Fetches buyer requests and custom jobs from SEOClerks matching the query.
        Returns a list of normalized job dictionaries.
        """
        clean_q = (query or "").strip().lower()
        if clean_q in ("all", "*", "any", "all requests", "all jobs"):
            clean_q = ""

        jobs: list[dict] = []
        seen_ids: set[str] = set()

        # Step 1: Query specific search endpoint if query provided
        if clean_q:
            search_url = f"https://www.seoclerks.com/want?s={urllib.parse.quote_plus(clean_q)}"
            logger.info(f"[SEOCLERKS] 🌐 Querying search endpoint: '{clean_q}'")
            html = self._get_page(search_url)
            if html:
                for j in self._parse_cards(html):
                    if j["job_id"] not in seen_ids:
                        seen_ids.add(j["job_id"])
                        jobs.append(j)

        # Step 2: Query Programming category feed
        logger.info("[SEOCLERKS] 🌐 Querying Programming category feed...")
        html_prog = self._get_page(PROGRAMMING_URL)
        if html_prog:
            for j in self._parse_cards(html_prog):
                if j["job_id"] not in seen_ids:
                    seen_ids.add(j["job_id"])
                    jobs.append(j)

        # Step 3: Query main Want-To-Buy general feed
        logger.info("[SEOCLERKS] 🌐 Querying latest Want-To-Buy feed...")
        html_want = self._get_page(WANT_URL)
        if html_want:
            for j in self._parse_cards(html_want):
                if j["job_id"] not in seen_ids:
                    seen_ids.add(j["job_id"])
                    jobs.append(j)

        # Step 4: Filter by query keyword if provided
        filtered: list[dict] = []
        for j in jobs:
            if clean_q:
                haystack = f"{j['title']} {j['description']} {j['category']}".lower()
                if clean_q not in haystack:
                    continue
            filtered.append(j)

        # Step 5: Fallback if keyword yielded 0 matches so channel is populated
        if not filtered and jobs:
            logger.info(
                f"[SEOCLERKS] ℹ️ Keyword '{query}' yielded 0 specific matches; "
                f"falling back to {len(jobs)} active platform jobs."
            )
            filtered = jobs

        logger.info(f"[SEOCLERKS] 📥 Total parsed jobs matching '{query}': {len(filtered)}")
        return filtered[:limit]

    def fetch_full_description(self, url: str) -> str:
        """Fetches full untruncated project brief from the job detail page."""
        if not url or not url.startswith("http"):
            return ""
        try:
            html = self._get_page(url)
            if html:
                soup = BeautifulSoup(html, "html.parser")
                elem = soup.select_one(".tab-pane.active .t-block, .t-block, .tab-content, #description")
                if elem:
                    # Clean up nested titles or extra buttons
                    text = elem.get_text(separator="\n", strip=True)
                    if text:
                        return text
        except Exception as e:
            logger.debug(f"[SEOCLERKS] Failed to fetch full description from {url}: {e}")
        return ""

    def _parse_cards(self, html: str) -> list[dict]:
        """Parses job cards from HTML response."""
        soup = BeautifulSoup(html, "html.parser")
        cards = soup.select(".product-card, .product-list")
        results = []

        for card in cards:
            job = self._parse_single_card(card)
            if job:
                results.append(job)

        return results

    def _parse_single_card(self, card) -> dict | None:
        """Extracts job attributes from a single .product-card container."""
        title_tag = card.select_one(".card-title a, .productlink a, h5 a")
        if not title_tag:
            return None

        url = title_tag.get("href", "").strip()
        title = title_tag.get_text(strip=True)
        if not url or not title:
            return None

        if not url.startswith("http"):
            url = urllib.parse.urljoin(BASE_URL, url)

        # Extract Category and Job ID from URL: /job/{category}/{id}/{slug}
        category = "Freelance Job"
        job_id = ""
        m = re.search(r"/job/([^/]+)/(\d+)/?", url)
        if m:
            category = m.group(1).replace("-", " ")
            job_id = f"seoclerks_{m.group(2)}"
        else:
            m_id = re.search(r"/(\d+)/", url)
            job_id = f"seoclerks_{m_id.group(1)}" if m_id else f"seoclerks_{abs(hash(url))}"

        # Budget / Price (e.g. Max $10, Max $100)
        budget = "Negotiable"
        budget_tag = card.select_one(".text-danger, .product-price, .alignright")
        if budget_tag:
            b_text = budget_tag.get_text(strip=True)
            if "$" in b_text or "USD" in b_text or "Max" in b_text:
                budget = b_text

        # Description preview
        p_desc = card.find("p")
        description = p_desc.get_text(strip=True) if p_desc else title

        # Client username
        client_name = "SEOClerks Buyer"
        user_link = card.find("a", href=re.compile(r"/user/([^/]+)/?"))
        if user_link:
            u_match = re.search(r"/user/([^/]+)/?", user_link.get("href", ""))
            if u_match:
                client_name = u_match.group(1).strip()
            elif user_link.get_text(strip=True):
                client_name = user_link.get_text(strip=True)

        return {
            "id": job_id,
            "job_id": job_id,
            "title": title,
            "url": url,
            "budget": budget,
            "description": description,
            "category": category,
            "posted_time": "Recently",
            "client_name": client_name,
            "proposals_count": 0,
            "experience_level": "Intermediate",
            "platform": "seoclerks",
        }
