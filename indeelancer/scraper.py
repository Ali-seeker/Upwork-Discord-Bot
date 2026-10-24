"""
indeelancer/scraper.py — High-speed REST API scraper for Indeelancer briefs.

Uses curl_cffi with Chrome 124 TLS impersonation to query Indeelancer's
public /api/brief/browse endpoint directly with 0 tokens, 0 cookies, and 0 Selenium.
"""

from typing import Any, Dict, List, Optional
import requests as py_requests
from curl_cffi import requests

from logger import get_logger

logger = get_logger(__name__)

BASE_URL = "https://www.indeelancer.com"
API_BROWSE_URL = f"{BASE_URL}/api/brief/browse"


class IndeelancerScraper:
    """
    Direct REST API client for Indeelancer project briefs.
    """

    def __init__(self, timeout: int = 30):
        self.timeout = timeout
        self.session = requests.Session(impersonate="chrome124")
        self.rate_limited_until: float = 0.0
        self.session.headers.update(
            {
                "Accept": "application/json, text/plain, */*",
                "Accept-Language": "en-US,en;q=0.9",
                "Referer": f"{BASE_URL}/find-work",
                "Sec-Fetch-Dest": "empty",
                "Sec-Fetch-Mode": "cors",
                "Sec-Fetch-Site": "same-origin",
            }
        )

    def fetch_jobs(self, query: str = "automation", limit: int = 15) -> List[Dict[str, Any]]:
        """
        Fetches the latest project briefs matching the given query.

        Args:
            query: Search query (e.g. 'automation', 'python'). If 'all', searches without keyword.
            limit: Maximum number of briefs to return.

        Returns:
            List of normalized job dictionaries.
        """
        now = time.time()
        if now < self.rate_limited_until:
            rem = int(self.rate_limited_until - now)
            logger.debug(f"[INDEELANCER] In cooldown ({rem}s left). Skipping fetch.")
            return []

        params: Dict[str, Any] = {
            "sortBy": "createdAt",
            "sortOrder": "desc",
            "page": 1,
            "limit": limit,
        }

        clean_query = query.strip()
        if clean_query and clean_query.lower() not in ("all", "*"):
            params["search"] = clean_query

        logger.info(f"[INDEELANCER] 🌐 Querying {API_BROWSE_URL} with params: {params}")

        resp = None
        try:
            resp = self.session.get(API_BROWSE_URL, params=params, timeout=self.timeout)
        except Exception as e:
            logger.warning(
                f"[INDEELANCER] ⚠️ curl_cffi connection issue ({e}). Retrying with resilient HTTP client..."
            )
            try:
                resp = py_requests.get(
                    API_BROWSE_URL,
                    params=params,
                    headers={
                        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
                        "Accept": "application/json, text/plain, */*",
                        "Referer": f"{BASE_URL}/find-work",
                    },
                    timeout=self.timeout,
                )
            except Exception as fallback_err:
                self.rate_limited_until = time.time() + 60
                logger.warning(f"[INDEELANCER] ⚠️ Primary and fallback requests failed: {fallback_err}. Entering 60s cooldown.")
                return []

        try:
            if resp is None or resp.status_code != 200:
                code = resp.status_code if resp is not None else "No Response"
                text = resp.text[:200] if resp is not None else ""
                logger.warning(f"[INDEELANCER] ⚠️ API returned HTTP {code}: {text}")
                return []

            data = resp.json()
            if not data.get("success", False):
                logger.warning(f"[INDEELANCER] ⚠️ API returned success=False: {data}")
                return []

            briefs = data.get("data", [])
            logger.info(f"[INDEELANCER] 📥 Retrieved {len(briefs)} raw brief(s) from Indeelancer API")

            parsed_jobs = []
            for raw_brief in briefs:
                job = self.parse_job(raw_brief)
                if job:
                    parsed_jobs.append(job)

            return parsed_jobs

        except Exception as e:
            logger.error(f"[INDEELANCER] ❌ Error parsing briefs response: {e}")
            return []

    def parse_job(self, raw: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """
        Normalizes a raw Indeelancer brief object into the standardized job contract.
        """
        try:
            brief_id = str(raw.get("id", "")).strip()
            if not brief_id:
                return None

            title = str(raw.get("title", "")).strip() or "Untitled Indeelancer Brief"
            body = str(raw.get("body", "")).strip()

            # Format budget
            b_min = raw.get("budgetMin")
            b_max = raw.get("budgetMax")
            budget_str = "Budget not specified"

            if b_min is not None and b_max is not None:
                if b_min == b_max:
                    budget_str = f"${b_min}"
                else:
                    budget_str = f"${b_min} - ${b_max}"
            elif b_min is not None:
                budget_str = f"From ${b_min}"
            elif b_max is not None:
                budget_str = f"Up to ${b_max}"

            # Extract skills and priorities
            skill_list = []
            skill_reqs = raw.get("skillRequirements", [])
            if isinstance(skill_reqs, list):
                for req in skill_reqs:
                    if isinstance(req, dict):
                        skill_name = req.get("skill", {}).get("name", "")
                        priority = req.get("priority", "")
                        if skill_name:
                            if priority:
                                skill_list.append(f"{skill_name} ({priority})")
                            else:
                                skill_list.append(skill_name)
                    elif isinstance(req, str):
                        skill_list.append(req)

            skills_str = ", ".join(skill_list) if skill_list else "Software & IT"

            # Proposals count
            count_dict = raw.get("_count", {})
            proposals_count = int(count_dict.get("proposals", 0))

            # Buyer details
            buyer = raw.get("user", {}) or {}
            client_name = buyer.get("name", "").strip() or "Verified Buyer"
            client_location = str(raw.get("timezone", "")).strip() or "UTC"

            buyer_profile = buyer.get("BuyerProfile", {}) or {}
            trust_score = buyer_profile.get("trustScore")
            client_rating = f"Trust Score: {trust_score}" if trust_score is not None else "Verified Buyer"

            # Canonical URL
            url = f"{BASE_URL}/find-work#brief-{brief_id}"

            # Posted time
            created_at = raw.get("createdAt", "")

            return {
                "job_id": brief_id,
                "title": title,
                "description": body,
                "budget": budget_str,
                "skills": skills_str,
                "posted_time": created_at,
                "proposals_count": proposals_count,
                "payment_verified": True,  # Funded milestone escrow via Stripe
                "experience_level": "Intermediate",
                "client_name": client_name,
                "client_location": client_location,
                "client_rating": client_rating,
                "url": url,
            }

        except Exception as e:
            logger.warning(f"[INDEELANCER] ⚠️ Error parsing brief: {e}")
            return None
