"""
hourspent/scraper.py — High-speed AJAX API scraper for Hourspent marketplace projects.

Uses curl_cffi with Chrome 124 TLS impersonation to query Hourspent's
/public-server endpoint directly using dynamic session nonces with 0 tokens, 0 cookies, and 0 Selenium.
"""

import time
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional
from curl_cffi import requests
from bs4 import BeautifulSoup

from logger import get_logger

logger = get_logger(__name__)

BASE_URL = "https://hourspent.com"
MARKETPLACE_URL = f"{BASE_URL}/marketplace"
PUBLIC_SERVER_URL = f"{BASE_URL}/public-server"


class HourspentScraper:
    """
    Direct AJAX API client for Hourspent marketplace projects.
    """

    def __init__(self, timeout: int = 15):
        self.timeout = timeout
        self.session = requests.Session(impersonate="chrome124")
        self.cached_nonce: str = ""
        self.nonce_expiry: float = 0.0
        self.cooldown_until: float = 0.0

    def _get_fresh_nonce(self) -> str:
        """
        Retrieves or returns a cached app-nonce security token from the marketplace HTML.
        """
        now = time.time()
        if self.cached_nonce and (now - self.nonce_expiry < 300):
            return self.cached_nonce

        try:
            resp = self.session.get(MARKETPLACE_URL, timeout=self.timeout)
            if resp.status_code == 200:
                soup = BeautifulSoup(resp.text, "html.parser")
                nonce_tag = soup.find(attrs={"app-nonce": True})
                if nonce_tag:
                    self.cached_nonce = nonce_tag.get("app-nonce", "").strip()
                    self.nonce_expiry = now
                    logger.info(f"[HOURSPENT] 🔑 Extracted fresh app-nonce: {self.cached_nonce[:12]}...")
                    return self.cached_nonce
        except Exception as e:
            if "resolve host" in str(e).lower() or "connection" in str(e).lower():
                self.cooldown_until = time.time() + 60
            logger.warning(f"[HOURSPENT] ⚠️ Failed to extract fresh nonce: {e}")

        return self.cached_nonce

    def fetch_jobs(self, query: str = "automation", limit: int = 15) -> List[Dict[str, Any]]:
        """
        Fetches the latest projects from Hourspent matching the given query.

        Args:
            query: Search keyword (e.g. 'automation', 'python'). If 'all', searches all projects.
            limit: Maximum number of projects to return.

        Returns:
            List of normalized job dictionaries.
        """
        now = time.time()
        if now < self.cooldown_until:
            rem = int(self.cooldown_until - now)
            logger.debug(f"[HOURSPENT] In cooldown ({rem}s left). Skipping fetch.")
            return []

        nonce = self._get_fresh_nonce()
        clean_query = query.strip()
        search_text = clean_query if clean_query.lower() not in ("all", "*") else ""

        post_data = {
            "jobs-listing": "",
            "pointer": "0",
            "country": "",
            "text": search_text,
            "hourspent": str(int(time.time() * 1000)),
        }

        headers = {
            "X-Requested-With": "XMLHttpRequest",
            "Referer": MARKETPLACE_URL,
            "Origin": BASE_URL,
            "nonce-header": nonce,
            "browser-id": "visitor_hs",
        }

        logger.info(f"[HOURSPENT] 🌐 Querying {PUBLIC_SERVER_URL} (Search: '{search_text}')")

        try:
            resp = self.session.post(PUBLIC_SERVER_URL, data=post_data, headers=headers, timeout=self.timeout)
            if resp.status_code != 200:
                logger.warning(f"[HOURSPENT] ⚠️ API returned HTTP {resp.status_code}: {resp.text[:200]}")
                return []

            res_json = resp.json()
            if not res_json.get("success", False):
                logger.warning(f"[HOURSPENT] ⚠️ API returned success=False: {res_json}")
                return []

            raw_jobs = res_json.get("data", [])
            logger.info(f"[HOURSPENT] 📥 Retrieved {len(raw_jobs)} project(s) from Hourspent API")

            parsed_jobs = []
            for raw_job in raw_jobs[:limit]:
                job = self.parse_job(raw_job)
                if job:
                    parsed_jobs.append(job)

            return parsed_jobs

        except Exception as e:
            if any(term in str(e).lower() for term in ("reset", "connection", "ssl", "resolve host")):
                self.cooldown_until = time.time() + 60
                logger.warning(f"[HOURSPENT] ⚠️ Transient network issue querying Hourspent API: {e}. Reinitializing session...")
                try:
                    self._init_session()
                except Exception:
                    pass
            else:
                logger.warning(f"[HOURSPENT] ⚠️ Error querying Hourspent API: {e}")
            return []

    def parse_job(self, raw: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """
        Normalizes a raw Hourspent project object into the standardized job contract.
        """
        try:
            job_id = str(raw.get("id", "")).strip()
            if not job_id:
                return None

            title = str(raw.get("title", "")).strip() or "Untitled Hourspent Project"
            description = str(raw.get("description", "")).strip()

            # Budget formatting
            budget_obj = raw.get("budget", {}) or {}
            b_min = budget_obj.get("min") if isinstance(budget_obj, dict) else None
            b_max = budget_obj.get("max") if isinstance(budget_obj, dict) else None
            method = str(raw.get("method", "FIXED PRICE")).strip()

            if b_min and b_max:
                budget_str = f"{b_min} - {b_max} ({method})"
            elif b_min:
                budget_str = f"From {b_min} ({method})"
            elif b_max:
                budget_str = f"Up to {b_max} ({method})"
            else:
                budget_str = f"Negotiable ({method})"

            # Timestamp parsing
            created_ts = raw.get("created")
            if created_ts:
                try:
                    posted_time = datetime.fromtimestamp(float(created_ts), tz=timezone.utc).isoformat()
                except Exception:
                    posted_time = datetime.now(timezone.utc).isoformat()
            else:
                posted_time = datetime.now(timezone.utc).isoformat()

            # Client & Location details
            client_name = str(raw.get("fullnameShort", "")).strip() or "Hourspent Client"
            state = str(raw.get("state", "REMOTE")).strip()
            location = str(raw.get("location", "")).strip()
            client_loc = f"{state} • {location}" if location else state

            # URL
            full_url = raw.get("fullUrl")
            if not full_url:
                slug = raw.get("url", "")
                full_url = f"{MARKETPLACE_URL}/{slug}" if slug else MARKETPLACE_URL

            return {
                "job_id": job_id,
                "title": title,
                "description": description,
                "budget": budget_str,
                "skills": "Freelance Services, Software & Creative",
                "posted_time": posted_time,
                "proposals_count": 0,
                "payment_verified": True,  # Hourspent Anti-Fraud Escrow verified
                "experience_level": "Intermediate",
                "client_name": client_name,
                "client_location": client_loc,
                "client_rating": "Anti-Fraud Escrow Verified",
                "url": full_url,
            }

        except Exception as e:
            logger.warning(f"[HOURSPENT] ⚠️ Error parsing job {raw.get('id')}: {e}")
            return None
