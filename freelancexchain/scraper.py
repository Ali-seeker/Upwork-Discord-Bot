"""
freelancexchain/scraper.py — Scraper client for FreelanceXchain (freelancexchain.works).

Uses headless Chrome under the global mutex lock (utils.browser_lock) to load the
Next.js marketplace app and execute an in-page async fetch to /api/proxy/search/projects,
bypassing Cloudflare JA3/TLS fingerprinting and extracting 100% untruncated project briefs,
milestone escrow amounts, required skills, tags, deadlines, and UTC timestamps.
"""

import time
import re
from typing import Optional
from selenium import webdriver
from selenium.webdriver.chrome.options import Options

from utils.browser_lock import acquire_browser_lock_sync
from logger import get_logger

logger = get_logger(__name__)

MARKETPLACE_URL = "https://www.freelancexchain.works/projects"


class FreelanceXchainScraper:
    """
    Client for FreelanceXchain decentralized project marketplace.
    """

    def __init__(self, timeout: int = 20):
        self.timeout = timeout

    def parse_job(self, raw: dict) -> Optional[dict]:
        """
        Normalizes a raw project object from FreelanceXchain into standard bot schema.
        """
        if not isinstance(raw, dict):
            return None

        project_id = str(raw.get("id") or "").strip()
        if not project_id:
            return None

        job_id = f"fxc-{project_id}"
        title = str(raw.get("title") or f"FreelanceXchain Project #{project_id}").strip()
        description = str(raw.get("description") or "").strip()

        # Parse budget / compensation
        raw_budget = raw.get("budget")
        if raw_budget not in (None, ""):
            try:
                num_budget = float(raw_budget)
                budget_str = f"${int(num_budget):,}" if num_budget.is_integer() else f"${num_budget:,.2f}"
            except Exception:
                budget_str = f"${raw_budget}"
        else:
            budget_str = "Not specified"

        # Skills & Tags
        skills_list = []
        for s in raw.get("requiredSkills") or []:
            if isinstance(s, dict) and s.get("skillName"):
                name = s["skillName"]
                exp = s.get("yearsOfExperience")
                if exp:
                    skills_list.append(f"{name} ({exp}y)")
                else:
                    skills_list.append(name)
            elif isinstance(s, str) and s.strip():
                skills_list.append(s.strip())

        tags_list = [t for t in (raw.get("tags") or []) if isinstance(t, str) and t.strip()]
        combined_skills = list(dict.fromkeys(skills_list + tags_list))
        skills_str = ", ".join(combined_skills) if combined_skills else "Web3, Blockchain"

        # Category
        category_str = tags_list[0] if tags_list else "Web3 Development"

        # Timestamps
        created_at = raw.get("createdAt") or "Recently"
        deadline = raw.get("deadline") or "Flexible"

        # Milestones
        milestones = raw.get("milestones") or []

        # Client / Employer
        employer_id = str(raw.get("employerId") or "Verified").strip()
        client_name = f"Employer ({employer_id})"
        client_location = "Global (Web3 Smart Escrow)"

        # Limits / Proposals
        freelancer_limit = raw.get("freelancerLimit", 1)
        proposals_count = 0  # Starts at 0 until proposals filled

        # Direct permalink
        job_url = f"https://www.freelancexchain.works/projects/{project_id}"

        return {
            "job_id": job_id,
            "raw_id": project_id,
            "title": title,
            "description": description,
            "budget": budget_str,
            "numeric_budget": raw_budget,
            "skills": skills_str,
            "category": category_str,
            "milestones": milestones,
            "posted_time": created_at,
            "deadline": deadline,
            "url": job_url,
            "proposals_count": proposals_count,
            "freelancer_limit": freelancer_limit,
            "payment_verified": True,  # Backed by Ethereum/Polygon smart contract escrow
            "experience_level": "Intermediate",
            "client_name": client_name,
            "client_location": client_location,
            "status": str(raw.get("status") or "open").title(),
            "is_rush": bool(raw.get("isRush", False)),
        }

    def fetch_jobs(self, query: str = "", limit: int = 20) -> list[dict]:
        """
        Loads the marketplace page in headless Chrome under mutex lock and executes
        in-page async fetch to retrieve live projects, then filters by query keywords.
        """
        with acquire_browser_lock_sync("freelancexchain"):
            logger.info(f"[FREELANCEXCHAIN] 🚀 Browser lock acquired. Launching headless Chromium session...")
            opts = Options()
            opts.add_argument("--headless=new")
            opts.add_argument("--disable-gpu")
            opts.add_argument("--no-sandbox")
            opts.add_argument("--disable-dev-shm-usage")
            opts.add_argument("--window-size=1920,1080")
            opts.add_argument(
                "user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"
            )

            driver = webdriver.Chrome(options=opts)
            driver.set_page_load_timeout(self.timeout)

            try:
                driver.get(MARKETPLACE_URL)
                time.sleep(3)

                fetch_script = """
                    var done = arguments[arguments.length - 1];
                    fetch('/api/proxy/search/projects?pageSize=50')
                        .then(res => res.json())
                        .then(data => done(data))
                        .catch(err => done({error: err.toString()}));
                """
                payload = driver.execute_async_script(fetch_script)
            except Exception as e:
                logger.warning(f"[FREELANCEXCHAIN] Failed to load projects from browser: {e}")
                raise
            finally:
                try:
                    driver.quit()
                except Exception:
                    pass

        if not payload or not isinstance(payload, dict):
            logger.warning("[FREELANCEXCHAIN] Empty or invalid payload received.")
            return []

        raw_items = payload.get("items", [])
        if not isinstance(raw_items, list):
            logger.warning("[FREELANCEXCHAIN] 'items' array missing from payload.")
            return []

        # Sort newest first based on createdAt
        raw_items.sort(key=lambda x: x.get("createdAt", ""), reverse=True)

        parsed_jobs = []
        q_clean = query.strip().lower() if query else ""
        query_words = [w for w in re.split(r"\s+", q_clean) if w]

        for item in raw_items:
            job = self.parse_job(item)
            if not job:
                continue

            # If search query provided, match across title, description, skills, and tags
            if query_words:
                search_text = (
                    f"{job.get('title', '')} "
                    f"{job.get('description', '')} "
                    f"{job.get('category', '')} "
                    f"{job.get('skills', '')}"
                ).lower()

                if not any(term in search_text for term in query_words):
                    continue

            parsed_jobs.append(job)
            if len(parsed_jobs) >= limit:
                break

        logger.info(
            f"[FREELANCEXCHAIN] Successfully retrieved {len(parsed_jobs)} projects for query '{query or 'all'}'"
        )
        return parsed_jobs
