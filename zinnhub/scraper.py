"""
zinnhub/scraper.py — High-speed HTTP scraper for Zinn Hub (zinnhub.com).
Extracts live freelance and contract project listings from Zinn Hub's project catalogue.
Uses curl_cffi with Chrome 124 TLS impersonation.
Requires 0 Selenium, 0 headless browser overhead, and 0 authentication tokens.
"""

import re
import urllib.parse
from bs4 import BeautifulSoup
from curl_cffi import requests

from zinnhub.config import JOBS_PER_PAGE
from logger import get_logger

logger = get_logger(__name__)

ZINNHUB_BASE_URL = "https://zinnhub.com"
ZINNHUB_PROJECTS_URL = "https://zinnhub.com/projects/"


class ZinnHubScraper:
    """
    Direct HTTP scraper for the Zinn Hub marketplace.
    Uses Chrome 124 TLS fingerprinting to fetch public project feeds and single-project
    untruncated project briefs.
    """

    def __init__(self):
        self.session = requests.Session(impersonate="chrome124")

    def fetch_jobs(self, query: str = "", limit: int = JOBS_PER_PAGE) -> list[dict]:
        """
        Fetches active projects from Zinn Hub matching the specified query.
        Returns a list of standardized job dictionaries.
        """
        jobs = []
        headers = {
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8",
            "Accept-Language": "en-US,en;q=0.9",
            "Sec-Fetch-Dest": "document",
            "Sec-Fetch-Mode": "navigate",
            "Sec-Fetch-Site": "same-origin",
            "Upgrade-Insecure-Requests": "1",
        }

        query_clean = query.strip() if query else ""
        if query_clean and query_clean.lower() != "automation":
            encoded = urllib.parse.quote_plus(query_clean)
            target_url = f"{ZINNHUB_PROJECTS_URL}?q={encoded}"
        else:
            # Main catalogue contains all recent active projects
            target_url = ZINNHUB_PROJECTS_URL

        try:
            resp = self.session.get(target_url, headers=headers, timeout=20)
        except Exception as e:
            logger.error(f"[ZINNHUB] Network error accessing '{target_url}': {e}")
            return []

        if resp.status_code != 200:
            logger.warning(f"[ZINNHUB] HTTP {resp.status_code} accessing '{target_url}'")
            return []

        soup = BeautifulSoup(resp.text, "html.parser")
        cards = soup.select(".zp-card.zp-project-card")
        if not cards:
            logger.info(f"[ZINNHUB] No project cards found on page for query '{query_clean}'")
            return []

        for card in cards[:limit]:
            try:
                job_data = self._parse_card(card)
                if job_data:
                    jobs.append(job_data)
            except Exception as e:
                logger.error(f"[ZINNHUB] Error parsing project card: {e}")

        # If user requested more jobs than the initial 10 cards, fetch next pages via Zinn Hub's AJAX endpoint
        if len(jobs) < limit:
            match = re.search(r"var zp_ajax\s*=\s*({[^}]+});", resp.text)
            if match:
                try:
                    import json
                    ajax_data = json.loads(match.group(1))
                    ajax_url = ajax_data.get("url")
                    nonce = ajax_data.get("nonce")
                    page = 2

                    while len(jobs) < limit and ajax_url and nonce:
                        load_url = f"{ajax_url}?action=zp_load_more_hub&nonce={nonce}&page={page}&type=open"
                        resp_more = self.session.get(load_url, headers=headers, timeout=15)
                        if resp_more.status_code != 200:
                            break

                        d = resp_more.json()
                        if not d.get("success"):
                            break

                        html = d.get("data", {}).get("html", "")
                        if not html:
                            break

                        soup_more = BeautifulSoup(html, "html.parser")
                        cards_more = soup_more.select(".zp-card.zp-project-card")
                        if not cards_more:
                            break

                        for card in cards_more:
                            if len(jobs) >= limit:
                                break
                            job_data = self._parse_card(card)
                            if job_data:
                                jobs.append(job_data)

                        if not d.get("data", {}).get("has_more"):
                            break
                        page += 1
                except Exception as e:
                    logger.debug(f"[ZINNHUB] Error fetching additional pages: {e}")

        logger.info(f"[ZINNHUB] Extracted {len(jobs)} projects from catalogue")
        return jobs

    def _parse_card(self, card) -> dict | None:
        """Parses a single .zp-card.zp-project-card element into a normalized dictionary."""
        title_el = card.select_one("h3 a")
        if not title_el:
            return None

        title = title_el.get_text(strip=True)
        href = title_el.get("href", "")
        url = urllib.parse.urljoin(ZINNHUB_BASE_URL, href) if href else ZINNHUB_PROJECTS_URL

        # ID extraction: data-zh-imp-id or slug
        imp_id = card.get("data-zh-imp-id")
        if imp_id:
            job_id = f"zh-{imp_id}"
        else:
            slug_match = re.search(r"/projects/([^/]+)/?", href)
            job_id = f"zh-{slug_match.group(1)}" if slug_match else f"zh-{hash(title)}"

        # Excerpt
        excerpt_el = card.select_one(".zp-project-excerpt")
        excerpt = excerpt_el.get_text(separator=" ", strip=True) if excerpt_el else ""

        # Budget extraction: inspect data-usd-cents or currency text
        budget_spans = card.select(".zcur")
        cents_values = [s.get("data-usd-cents") for s in budget_spans if s.get("data-usd-cents")]
        text_values = [s.get_text(strip=True) for s in budget_spans if s.get_text(strip=True)]

        if cents_values:
            numeric_amounts = [float(c) / 100.0 for c in cents_values if c.isdigit()]
            if len(numeric_amounts) == 1:
                budget_str = f"${numeric_amounts[0]:,.2f} USD"
            elif len(numeric_amounts) > 1:
                budget_str = f"${min(numeric_amounts):,.2f} – ${max(numeric_amounts):,.2f} USD"
            else:
                budget_str = " – ".join(text_values) if text_values else "Not specified"
        elif text_values:
            budget_str = " – ".join(text_values)
        else:
            budget_str = "Not specified"

        # Leaf metadata items
        leafs = [l.get_text(strip=True) for l in card.select(".zp-leaf")]
        proposals_count = 0
        tier = "Standard"
        experience_level = "Intermediate"
        client_name = ""
        client_company = ""
        skills = []
        posted_time = "Recently"

        for leaf in leafs:
            lower = leaf.lower()
            # Proposals
            if "proposal" in lower:
                nums = re.findall(r"\d+", leaf)
                if nums:
                    proposals_count = int(nums[0])
            # Tier
            elif any(t in lower for t in ("standard", "starter", "urgent", "enterprise", "expert")):
                if "standard" in lower:
                    tier = "Standard"
                    experience_level = "Intermediate"
                elif "starter" in lower:
                    tier = "Starter"
                    experience_level = "Entry Level"
                elif any(x in lower for x in ("expert", "enterprise")):
                    tier = "Enterprise"
                    experience_level = "Expert"
                else:
                    tier = leaf
            # Client info (e.g. "Author·Company" or "Author · Company")
            elif "·" in leaf or "•" in leaf:
                parts = re.split(r"[·•]", leaf)
                if len(parts) >= 2:
                    client_name = parts[0].strip()
                    client_company = parts[1].strip()
                elif parts:
                    client_name = parts[0].strip()
            # Category / Skills
            elif any(cat in lower for cat in ("software", "development", "ai", "automation", "design", "workflow", "marketing", "web")):
                skills.append(leaf)
            # Posted time
            elif any(w in lower for w in ("ago", "yesterday", "today", "hour", "day", "min")):
                posted_time = leaf

        # Check description text for intermediate indicators if not set
        if "intermediate" in excerpt.lower() or "mid-level" in excerpt.lower() or tier == "Standard":
            experience_level = "Intermediate"

        # If excerpt mentions client details
        if not client_name:
            client_name = "Zinn Hub Client"

        skills_str = ", ".join(skills) if skills else "Automation, Software Development"

        return {
            "job_id": job_id,
            "title": title,
            "url": url,
            "description": excerpt,
            "budget": budget_str,
            "skills": skills_str,
            "proposals_count": proposals_count,
            "experience_level": experience_level,
            "tier": tier,
            "payment_verified": True,  # Zinn Hub requires pre-funded deposit/escrow for active listings
            "client_name": client_name,
            "client_company": client_company,
            "client_location": "London, UK / Global",
            "posted_time": posted_time,
            "platform": "zinnhub",
        }

    def fetch_full_job_details(self, job_url: str) -> str:
        """
        Fetches the single project page from Zinn Hub to extract 100% untruncated brief.
        """
        if not job_url or not job_url.startswith("http"):
            return ""

        headers = {
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            "Accept-Language": "en-US,en;q=0.9",
        }

        try:
            resp = self.session.get(job_url, headers=headers, timeout=15)
            if resp.status_code == 200:
                soup = BeautifulSoup(resp.text, "html.parser")
                desc_el = soup.select_one(".zp-project-description") or soup.select_one(".zp-project-single")
                if desc_el:
                    return desc_el.get_text(separator="\n\n", strip=True)
        except Exception as e:
            logger.warning(f"[ZINNHUB] Could not fetch full details page {job_url}: {e}")

        return ""
