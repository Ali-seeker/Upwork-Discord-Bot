"""
peopleperhour/scraper.py — PeoplePerHour freelance jobs scraper.
Extracts structured project entities from server-side rendered React state.
"""

import re
import json
import urllib.parse
from curl_cffi import requests
from logger import get_logger

logger = get_logger(__name__)

PPH_BASE_URL = "https://www.peopleperhour.com"
CURRENCY_SYMBOLS = {
    "GBP": "£",
    "USD": "$",
    "EUR": "€",
}


class PeoplePerHourScraper:
    """
    Scrapes freelance jobs from PeoplePerHour.com by parsing window.PPHReact.initialState.
    Uses curl_cffi with chrome124 impersonation.
    """

    def __init__(self):
        self.session = requests.Session(impersonate="chrome124")
        self.session.headers.update({
            "accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,*/*;q=0.8",
            "accept-language": "en-US,en;q=0.9",
            "user-agent": (
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"
            ),
        })

    def fetch_jobs(self, search_query: str, limit: int = 20) -> list[dict]:
        """
        Fetches active job listings matching search_query from PeoplePerHour.
        Automatically paginates across search pages when limit > 20.

        Args:
            search_query: Search term (e.g., 'automation', 'python')
            limit: Maximum number of jobs to return (default 20)

        Returns:
            List of standardized job dictionaries.
        """
        # PeoplePerHour routes keyword searches to slug URLs: /freelance-{slug}-jobs
        # e.g., 'automation' -> '/freelance-automation-jobs?sort=latest'
        raw_query = search_query.strip()
        if raw_query.startswith("http://") or raw_query.startswith("https://"):
            base_url = raw_query.split("?")[0]
            parsed = urllib.parse.urlparse(raw_query)
            params = urllib.parse.parse_qs(parsed.query)
            q_val = params.get("q", [None])[0] or params.get("query", [None])[0]
            if q_val and "freelance-jobs" in base_url:
                slug = re.sub(r"[^a-zA-Z0-9]+", "-", q_val.strip().lower()).strip("-")
                base_url = f"{PPH_BASE_URL}/freelance-{slug}-jobs"
        else:
            slug = re.sub(r"[^a-zA-Z0-9]+", "-", raw_query.lower()).strip("-")
            if slug:
                base_url = f"{PPH_BASE_URL}/freelance-{slug}-jobs"
            else:
                base_url = f"{PPH_BASE_URL}/freelance-jobs"

        all_jobs = []
        page = 1
        max_pages = max(1, (limit + 19) // 20)

        while page <= max_pages and len(all_jobs) < limit:
            search_url = f"{base_url}?sort=latest&page={page}"

            max_retries = 3
            html = ""
            for attempt in range(max_retries):
                try:
                    response = self.session.get(search_url, timeout=25)
                    if response.status_code == 200:
                        html = response.text
                        break
                    logger.warning(
                        f"PeoplePerHour returned HTTP {response.status_code} on page {page} (attempt {attempt + 1}/{max_retries})"
                    )
                except Exception as e:
                    logger.warning(
                        f"Error requesting PeoplePerHour on page {page}: {e} (attempt {attempt + 1}/{max_retries})"
                    )

            if not html:
                logger.error(f"Failed to fetch PeoplePerHour jobs for '{search_query}' on page {page}.")
                break

            remaining = limit - len(all_jobs)
            page_jobs = self.parse_projects_from_html(html, search_query, limit=remaining)
            if not page_jobs:
                break

            all_jobs.extend(page_jobs)
            if len(page_jobs) < 20:
                # Reached last page of results
                break

            page += 1

        pages_scraped = page if all_jobs else 0
        logger.info(f"[PEOPLEPERHOUR] 📄 Scraped {len(all_jobs)} total jobs across {pages_scraped} page(s) from PeoplePerHour for '{search_query}'.")
        return all_jobs

    def parse_projects_from_html(self, html: str, search_query: str, limit: int = 20) -> list[dict]:
        """
        Extracts and parses project entities from window.PPHReact.initialState in the HTML.
        """
        # Match window.PPHReact.initialState = { ... };
        m = re.search(r"window\.PPHReact\.initialState\s*=\s*(\{.*?\});\s*(?:window|\n|<)", html)
        if not m:
            logger.warning(f"Could not find window.PPHReact.initialState for '{search_query}'.")
            return []

        try:
            state = json.loads(m.group(1))
        except Exception as e:
            logger.error(f"Failed to parse PPHReact JSON state: {e}")
            return []

        projects_dict = state.get("entities", {}).get("projects", {})
        if not projects_dict:
            return []

        parsed_jobs = []
        for raw_proj in projects_dict.values():
            if len(parsed_jobs) >= limit:
                break

            try:
                attr = raw_proj.get("attributes", {})
                pid = str(attr.get("proj_id") or raw_proj.get("id", ""))
                title = attr.get("title", "Untitled Project").strip()
                desc = attr.get("proj_desc", "").strip()

                currency = attr.get("currency", "GBP")
                sign = CURRENCY_SYMBOLS.get(currency, currency)
                raw_budget = attr.get("budget", 0)
                proj_type = attr.get("project_type", "fixed")

                if proj_type == "hourly":
                    budget_str = f"{sign}{raw_budget:,.0f}/hr {currency}" if raw_budget else f"Hourly ({currency})"
                    type_label = "Hourly Project"
                else:
                    budget_str = f"{sign}{raw_budget:,.0f} {currency} (Fixed)" if raw_budget else f"Fixed Price ({currency})"
                    type_label = "Fixed Price"

                # Category and tags as skills
                category = attr.get("category", {}).get("cate_name", "")
                sub_category = attr.get("sub_category", {}).get("subcate_name", "")
                tags = [t for t in [category, sub_category] if t]
                skills = ", ".join(tags)

                posted_dt = str(attr.get("posted_dt", ""))
                proposal_count = str(attr.get("proposalCount", 0))

                url = attr.get("url") or f"{PPH_BASE_URL}/freelance-jobs/{pid}"

                is_pre_funded = bool(attr.get("isPreFundedJob", False))
                duration = attr.get("duration") or ""

                # Client details from attributes.client
                client_obj = attr.get("client") or {}
                client_name = client_obj.get("public_name") or client_obj.get("fname") or "PPH Client"
                client_country = client_obj.get("country") or "International"
                client_city = client_obj.get("city") or ""
                client_location = f"{client_city}, {client_country}" if client_city else client_country
                client_member_since = client_obj.get("reg_dt") or ""
                client_id = str(client_obj.get("mem_id") or attr.get("client_id") or "")
                client_verified = bool(client_obj.get("verified") == "1" or is_pre_funded)

                # Experience level extraction
                text_lower = f"{title} {desc} {skills}".lower()
                if "entry" in text_lower or "beginner" in text_lower:
                    exp_level = "Entry Level"
                elif "expert" in text_lower or "senior" in text_lower:
                    exp_level = "Expert"
                else:
                    exp_level = "Intermediate"

                parsed_jobs.append({
                    "job_id": pid,
                    "title": title,
                    "description": desc,
                    "budget": budget_str,
                    "skills": skills,
                    "posted_time": posted_dt,
                    "proposal_count": proposal_count,
                    "proposals_count": proposal_count,
                    "experience_level": exp_level,
                    "duration": duration,
                    "client_name": client_name,
                    "client_country": client_country,
                    "client_location": client_location,
                    "client_member_since": client_member_since,
                    "client_id": client_id,
                    "payment_verified": client_verified,
                    "project_type": type_label,
                    "category": category,
                    "sub_category": sub_category,
                    "url": url,
                    "currency": currency,
                })
            except Exception as e:
                logger.warning(f"Error parsing PeoplePerHour project: {e}")
                continue

        logger.debug(f"[PEOPLEPERHOUR] Parsed {len(parsed_jobs)} jobs from current page for '{search_query}'.")
        return parsed_jobs
