"""
soyfreelancer/scraper.py — High-speed Algolia REST API client and data extractor for SoyFreelancer.
"""

import time
import requests
from datetime import datetime, timezone
from curl_cffi import requests as cureq

from logger import get_logger

logger = get_logger(__name__)

ALGOLIA_APP_ID = "JLJ22SZ55L"
ALGOLIA_API_KEY = "f2950f5942bae3beff5d942850639261"
ALGOLIA_INDEX_NAME = "soyfreelancer.com_projects"
ALGOLIA_QUERY_URL = f"https://{ALGOLIA_APP_ID}-dsn.algolia.net/1/indexes/{ALGOLIA_INDEX_NAME}/query"

BUDGETS_MAP = {
    0: "Abierto a negociación",
    2: "US$25.00 - US$100.00",
    3: "US$101.00 - US$200.00",
    4: "US$201.00 - US$300.00",
    5: "US$301.00 - US$400.00",
    6: "US$401.00 - US$500.00",
    7: "US$501.00 - US$700.00",
    8: "US$701.00 - US$900.00",
    9: "US$901.00 - US$1,100.00",
    10: "US$1,101.00 - US$1,200.00",
    11: "US$1,201.00 - US$1,400.00",
    12: "US$1,601.00 - US$1,800.00",
    13: "US$1,801.00 - US$2,000.00",
    14: "US$2,001.00 - US$2,500.00",
    15: "US$2,501.00 - US$3,000.00",
}


class SoyFreelancerScraper:
    """Client for fetching and normalizing freelance projects from SoyFreelancer via Algolia."""

    def __init__(self, timeout: int = 15):
        self.timeout = timeout
        self.headers = {
            "X-Algolia-Application-Id": ALGOLIA_APP_ID,
            "X-Algolia-API-Key": ALGOLIA_API_KEY,
            "Content-Type": "application/json",
            "User-Agent": (
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"
            ),
        }

    def fetch_jobs(self, query: str = "", limit: int = 15) -> list[dict]:
        """
        Fetches projects from SoyFreelancer using Algolia InstantSearch endpoint.
        Returns a list of normalized job dictionaries.
        """
        clean_query = (query or "").strip()
        payload = {
            "query": clean_query,
            "hitsPerPage": max(limit, 10),
        }

        hits = []
        try:
            logger.info(f"[SOYFREELANCER] 🌐 Querying Algolia index '{ALGOLIA_INDEX_NAME}' for: '{clean_query}'")
            resp = cureq.post(
                ALGOLIA_QUERY_URL,
                headers=self.headers,
                json=payload,
                impersonate="chrome124",
                timeout=self.timeout,
            )
            if resp.status_code == 200:
                data = resp.json()
                hits = data.get("hits", [])
                logger.info(f"[SOYFREELANCER] 📥 Retrieved {len(hits)} raw hit(s) from Algolia")
            else:
                logger.warning(f"[SOYFREELANCER] ⚠️ Algolia returned HTTP {resp.status_code}: {resp.text[:200]}")
        except Exception as e:
            logger.warning(f"[SOYFREELANCER] ⚠️ Primary curl_cffi fetch error: {e}. Attempting fallback...")
            try:
                resp = requests.post(
                    ALGOLIA_QUERY_URL,
                    headers=self.headers,
                    json=payload,
                    timeout=self.timeout,
                )
                if resp.status_code == 200:
                    hits = resp.json().get("hits", [])
                    logger.info(f"[SOYFREELANCER] 📥 Fallback retrieved {len(hits)} raw hit(s)")
            except Exception as e2:
                logger.error(f"[SOYFREELANCER] ❌ Both primary and fallback requests failed: {e2}")
                return []

        jobs = []
        for raw in hits:
            job = self.parse_job(raw)
            if job:
                jobs.append(job)

        return jobs

    def parse_job(self, raw: dict) -> dict | None:
        """Normalizes a raw Algolia project hit into standard job contract dictionary."""
        object_id = str(raw.get("objectID") or "").strip()
        if not object_id:
            return None

        title = str(raw.get("projectTitle") or "").strip()
        if not title:
            return None

        description = str(raw.get("description") or "").strip()

        # Parse budget
        raw_budget = raw.get("budget")
        specific_budget = raw.get("specificBudget")
        budget_str = "Abierto a negociación"
        try:
            b_int = int(raw_budget) if raw_budget is not None else 0
            if b_int == 1 and specific_budget:
                budget_str = f"US${specific_budget:.2f}" if isinstance(specific_budget, (int, float)) else f"US${specific_budget}"
            elif b_int in BUDGETS_MAP:
                budget_str = BUDGETS_MAP[b_int]
        except Exception:
            if raw_budget:
                budget_str = str(raw_budget)

        # Parse skills
        skills_raw = raw.get("skills") or []
        skills = [str(s).strip() for s in skills_raw if str(s).strip()]

        # Parse category & subcategory
        category_obj = raw.get("category") or {}
        cat_name = category_obj.get("name", "") if isinstance(category_obj, dict) else str(category_obj)

        subcat_obj = raw.get("subCategory") or {}
        subcat_name = subcat_obj.get("name", "") if isinstance(subcat_obj, dict) else str(subcat_obj)

        # Parse preferred countries
        countries_raw = raw.get("countries") or []
        country_names = []
        if isinstance(countries_raw, list):
            for c in countries_raw:
                if isinstance(c, dict) and c.get("country"):
                    country_names.append(c["country"])
                elif isinstance(c, str):
                    country_names.append(c)

        countries_str = ", ".join(country_names) if country_names else "América Latina / Global"

        # Parse timestamps (epoch milliseconds)
        posted_ms = raw.get("posted") or raw.get("estimatedStartDate") or 0
        posted_time = ""
        relative_posted = "Recently"
        if posted_ms:
            try:
                dt = datetime.fromtimestamp(int(posted_ms) / 1000.0, timezone.utc)
                posted_time = dt.strftime("%Y-%m-%d %H:%M:%S UTC")
                diff_sec = (datetime.now(timezone.utc) - dt).total_seconds()
                if diff_sec < 60:
                    relative_posted = f"{int(diff_sec)}s ago"
                elif diff_sec < 3600:
                    relative_posted = f"{int(diff_sec // 60)}m ago"
                elif diff_sec < 86400:
                    relative_posted = f"{int(diff_sec // 3600)}h ago"
                else:
                    relative_posted = f"{int(diff_sec // 86400)}d ago"
            except Exception:
                posted_time = str(posted_ms)

        # Project type & badges
        p_type = raw.get("projectType", 0)
        type_str = "Proyecto Estándar"
        if p_type == 1:
            type_str = "Proyecto Élite"
        elif p_type == 2:
            type_str = "Empleo / Contratación"

        url = f"https://www.soyfreelancer.com/trabajos-freelance/job/{object_id}"

        return {
            "job_id": object_id,
            "title": title,
            "description": description,
            "budget": budget_str,
            "skills": skills,
            "category": cat_name,
            "sub_category": subcat_name,
            "countries": countries_str,
            "posted_time": posted_time,
            "relative_posted": relative_posted,
            "url": url,
            "project_type": type_str,
            "payment_verified": True,
            "experience_level": "Intermediate",
            "proposals_count": 0,
        }
