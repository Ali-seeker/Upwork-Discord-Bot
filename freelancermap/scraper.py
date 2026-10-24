"""
freelancermap/scraper.py — Scraper client for Freelancermap (freelancermap.com).

Extracts active IT freelance and contracting projects via curl_cffi with Chrome 124 TLS.
Parses the serialized initialResults JSON payload directly from the search response.
Requires zero tokens, zero cookies, and zero Selenium.
"""

import re
import json
import html
import urllib.parse
from datetime import datetime, timezone
from typing import List, Dict, Any, Optional

from curl_cffi import requests
from bs4 import BeautifulSoup
from logger import get_logger

logger = get_logger(__name__)

BASE_URL = "https://www.freelancermap.com"
SEARCH_URL = "https://www.freelancermap.com/projects"


def _clean_html_text(raw_html: str) -> str:
    """Converts HTML markup into clean, formatted plaintext."""
    if not raw_html:
        return ""
    text = re.sub(r"<\s*br\s*/?>", "\n", raw_html, flags=re.IGNORECASE)
    text = re.sub(r"<\s*/\s*p\s*>", "\n\n", text, flags=re.IGNORECASE)
    text = re.sub(r"<\s*li\s*>", "\n• ", text, flags=re.IGNORECASE)
    text = re.sub(r"<\s*/\s*li\s*>", "", text, flags=re.IGNORECASE)
    text = re.sub(r"<[^>]+>", "", text)
    text = html.unescape(text)
    # Collapse excess blank lines
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def _parse_timestamp(val: Any) -> int:
    """Parses ISO timestamp string or epoch integer to unix epoch timestamp."""
    if not val:
        return int(datetime.now(timezone.utc).timestamp())
    if isinstance(val, (int, float)):
        return int(val)
    if isinstance(val, str):
        try:
            dt = datetime.fromisoformat(val)
            return int(dt.timestamp())
        except Exception:
            pass
        # Try DD.MM.YYYY
        m = re.match(r"(\d{2})\.(\d{2})\.(\d{4})", val.strip())
        if m:
            day, month, year = int(m.group(1)), int(m.group(2)), int(m.group(3))
            dt = datetime(year, month, day, tzinfo=timezone.utc)
            return int(dt.timestamp())
    return int(datetime.now(timezone.utc).timestamp())


def _extract_budget(raw_text: str, budget_obj: Any) -> tuple[str, Optional[float]]:
    """Extracts budget / rate string and numeric ceiling from project metadata or text."""
    if budget_obj:
        if isinstance(budget_obj, (int, float)):
            return f"€{budget_obj}", float(budget_obj)
        if isinstance(budget_obj, dict):
            val = budget_obj.get("value") or budget_obj.get("amount") or budget_obj.get("max")
            if val:
                return f"€{val}", float(val)

    # Scan description for rate patterns e.g. "€495/Day", "€85/hr", "£500/day", "Rate: ...", "Hourly rate: ..."
    rate_patterns = [
        r"(?:Rate|Hourly rate|Daily rate|Stundensatz|Tagessatz)[:\s]*([€$£]\s*\d+(?:[.,]\d+)?(?:\s*/\s*(?:hr|hour|day|Tag|Stunde|h|d))?)",
        r"([€$£]\s*\d+(?:[.,]\d+)?\s*/\s*(?:hr|hour|day|Tag|Stunde|h|d))",
        r"(\d+(?:[.,]\d+)?\s*[€$£]\s*/\s*(?:hr|hour|day|Tag|Stunde|h|d))",
    ]
    for pat in rate_patterns:
        m = re.search(pat, raw_text, re.IGNORECASE)
        if m:
            rate_str = m.group(1).strip()
            num_m = re.search(r"\d+(?:[.,]\d+)?", rate_str)
            num_val = float(num_m.group(0).replace(",", ".")) if num_m else None
            return rate_str, num_val

    return "Negotiable / Contract", None


def parse_project_dict(p: dict) -> dict:
    """Normalizes raw initialResults project dictionary into canonical bot schema."""
    jid = str(p.get("id") or "")
    slug = p.get("slug") or f"project-{jid}"
    full_url = f"{BASE_URL}/project/{slug}"
    title = (p.get("title") or "Freelancermap Project").strip()

    raw_desc = p.get("description") or ""
    description = _clean_html_text(raw_desc)

    company = p.get("company")
    if not company:
        poster = p.get("poster") or {}
        company = poster.get("company") or poster.get("name") or "Direct Client"
    company = company.strip()

    country_obj = p.get("country") or {}
    country_name = country_obj.get("name") or country_obj.get("nameEn") or ""
    city = (p.get("city") or "").strip()

    locations_list = []
    if city:
        locations_list.append(city)
    if country_name:
        locations_list.append(country_name)
    location_str = ", ".join(locations_list) if locations_list else "European Union / Global"

    contract_info = p.get("projectContractType") or {}
    remote_pct = contract_info.get("remoteInPercent", 0)
    contract_type_raw = contract_info.get("type", "contracting")

    if remote_pct >= 100:
        remote_mode = "100% Remote"
    elif remote_pct > 0:
        remote_mode = f"Hybrid ({remote_pct}% Remote)"
    else:
        remote_mode = "On-site"

    created_raw = p.get("created")
    created_ts = _parse_timestamp(created_raw)

    budget_str, numeric_budget = _extract_budget(description, p.get("budget"))

    # Skills extraction
    skills = []
    raw_skills = p.get("skills") or []
    if isinstance(raw_skills, list):
        for s in raw_skills:
            if isinstance(s, str) and s:
                skills.append(s.strip())
            elif isinstance(s, dict) and s.get("name"):
                skills.append(s["name"].strip())

    return {
        "id": jid,
        "job_id": jid,
        "title": title,
        "url": full_url,
        "description": description,
        "company": company,
        "client_name": company,
        "location": location_str,
        "city": city,
        "country": country_name,
        "remote": remote_mode,
        "contract_type": "Freelance / Contracting",
        "budget": budget_str,
        "numeric_budget": numeric_budget,
        "skills": ", ".join(skills) if isinstance(skills, list) else str(skills or ""),
        "posted_time": created_raw or datetime.fromtimestamp(created_ts, tz=timezone.utc).isoformat(),
        "created_timestamp": created_ts,
        "client_verified": True,
        "payment_verified": True,
        "experience_level": "Intermediate",
        "proposals_count": 0,
        "platform": "freelancermap",
    }


def _parse_html_fallback(html_content: str) -> list[dict]:
    """Fallback DOM parser for .project-card elements when JSON script is missing."""
    soup = BeautifulSoup(html_content, "html.parser")
    cards = soup.select(".project-card")
    results = []
    for c in cards:
        title_el = c.select_one('[data-testid="title"]')
        if not title_el:
            continue
        title = title_el.get_text(strip=True)
        href = title_el.get("href", "")
        full_url = urllib.parse.urljoin(BASE_URL, href)
        
        # Extract ID from href e.g. /project/technical-analyst-3057503
        id_match = re.search(r"(\d+)$", href)
        jid = id_match.group(1) if id_match else href.split("/")[-1]

        created_el = c.select_one('[data-testid="created"]')
        created_str = created_el.get_text(strip=True) if created_el else ""
        created_ts = _parse_timestamp(created_str)

        city_el = c.select_one('[data-id="project-card-city"]')
        country_el = c.select_one('[data-id="project-card-country"]')
        loc = f"{city_el.get_text(strip=True) if city_el else ''} {country_el.get_text(strip=True) if country_el else ''}".strip()

        remote_el = c.select_one('[data-testid="remoteInPercent"]')
        remote = remote_el.get_text(strip=True) if remote_el else "Remote / On-site"

        info_divs = c.select(".project-info > div")
        company = info_divs[0].get_text(strip=True) if info_divs else "Direct Client"

        results.append({
            "id": jid,
            "job_id": jid,
            "title": title,
            "url": full_url,
            "description": title,
            "company": company,
            "client_name": company,
            "location": loc or "Europe / Global",
            "remote": remote,
            "contract_type": "Freelance",
            "budget": "Negotiable / Contract",
            "numeric_budget": None,
            "skills": "",
            "posted_time": created_str,
            "created_timestamp": created_ts,
            "client_verified": True,
            "payment_verified": True,
            "experience_level": "Intermediate",
            "proposals_count": 0,
            "platform": "freelancermap",
        })
    return results


def fetch_jobs(query: str = "automation", limit: int = 20) -> List[Dict[str, Any]]:
    """
    Fetches latest freelance projects from Freelancermap for the given search query.
    Extracts the serialized initialResults hydration state.
    """
    encoded_query = urllib.parse.quote_plus(query)
    target_url = f"{SEARCH_URL}?query={encoded_query}&sort=1"
    
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8",
        "Accept-Language": "en-US,en;q=0.9",
        "Referer": "https://www.freelancermap.com/",
    }

    try:
        resp = requests.get(
            target_url,
            headers=headers,
            impersonate="chrome124",
            timeout=35,
        )
        if resp.status_code != 200:
            logger.warning(f"[FREELANCERMAP] HTTP {resp.status_code} for query: '{query}'")
            return []

        soup = BeautifulSoup(resp.text, "html.parser")
        
        # Primary: Extract initialResults from JSON script tag
        for s in soup.find_all("script"):
            if s.string and "initialResults" in s.string:
                try:
                    data = json.loads(s.string)
                    results = data.get("initialResults", [])
                    if results:
                        parsed_jobs = [parse_project_dict(p) for p in results[:limit]]
                        logger.info(f"[FREELANCERMAP] Successfully parsed {len(parsed_jobs)} projects from initialResults JSON.")
                        return parsed_jobs
                except Exception as ex:
                    logger.warning(f"[FREELANCERMAP] Error parsing JSON script: {ex}")

        # Secondary: Fallback to DOM parsing
        dom_jobs = _parse_html_fallback(resp.text)
        if dom_jobs:
            logger.info(f"[FREELANCERMAP] Fallback DOM parser extracted {len(dom_jobs)} projects.")
            return dom_jobs[:limit]

        logger.info(f"[FREELANCERMAP] No projects found in page for query '{query}'")
        return []

    except Exception as e:
        err_msg = str(e)
        if any(term in err_msg.lower() for term in ("resolve host", "connection", "reset", "timeout", "timed out", "ssl")):
            logger.warning(f"[FREELANCERMAP] ⚠️ Network issue fetching '{query}': {e}")
        else:
            logger.warning(f"[FREELANCERMAP] ⚠️ Fetch error for query '{query}': {e}")
        return []
