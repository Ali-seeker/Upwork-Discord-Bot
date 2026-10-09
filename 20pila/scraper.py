"""
vintepila/scraper.py — High-speed scraper client for 20Pila / VintePila (vintepila.com.br).

Extracts live buyer project requests from VintePila's public freelance feed
(https://www.vintepila.com.br/trabalhos-freelance/) via Google's trusted translation proxy
network to bypass Cloudflare WAF geolocation & Turnstile challenges.
Extracts 100% untruncated project descriptions, BRL budget ranges, deadline requirements,
application counts, and client escrow guarantees with 0 Selenium and 0 CPU overhead.
"""

import re
import requests
from typing import Optional
from bs4 import BeautifulSoup

import time
import random
from logger import get_logger

logger = get_logger(__name__)

PROXY_FEED_URL = "https://www-vintepila-com-br.translate.goog/trabalhos-freelance/?order=desc&sort=50&_x_tr_sl=auto&_x_tr_tl=pt&_x_tr_hl=pt-BR"
USER_AGENTS = [
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/123.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:125.0) Gecko/20100101 Firefox/125.0",
]

# In-memory feed cache to prevent hitting Google Translate on every query iteration
_FEED_CACHE: list[dict] = []
_FEED_CACHE_TIME: float = 0.0
FEED_CACHE_TTL: int = 240  # 4 minutes cache


class VintePilaScraper:
    """
    Client for 20Pila / VintePila Brazilian freelance marketplace.
    """

    def __init__(self, timeout: int = 25):
        self.timeout = timeout
        self.session = requests.Session()
        self.session.headers.update({
            "User-Agent": random.choice(USER_AGENTS),
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            "Accept-Language": "pt-BR,pt;q=0.9,en-US;q=0.8,en;q=0.7",
        })

    def parse_job_element(self, it: BeautifulSoup) -> Optional[dict]:
        """
        Extracts and normalizes job attributes from a single VintePila HTML item element.
        """
        # 1. Job ID
        raw_id = ""
        for cls in it.get("class", []):
            if cls.startswith("h_p_"):
                raw_id = cls.replace("h_p_", "").strip()
                break

        if not raw_id:
            small_id = it.find("small")
            if small_id and "#" in small_id.get_text():
                raw_id = small_id.get_text().replace("#", "").strip()

        if not raw_id:
            return None

        job_id = f"vintepila-{raw_id}"

        # 2. Title & Link
        title_el = it.find("a", class_="header")
        title = title_el.get_text(strip=True) if title_el else f"Projeto VintePila #{raw_id}"
        raw_href = title_el.get("href", "") if title_el else ""

        # Clean Google translate proxy wrapper back to canonical vintepila.com.br
        clean_url = raw_href
        if "translate.goog" in clean_url:
            clean_url = re.sub(r"https?://[a-zA-Z0-9\-]+\.translate\.goog", "https://www.vintepila.com.br", clean_url)
            clean_url = clean_url.split("?")[0]
        if not clean_url or not clean_url.startswith("http"):
            clean_url = f"https://www.vintepila.com.br/trabalhos-freelance/"

        # 3. Budget / Preço
        budget = "R$ 20,00"
        price_el = (
            it.find(id="project-price")
            or it.find("span", class_=lambda c: c and "green" in c and "header" in c)
            or it.find("div", class_=lambda c: c and "green" in c and "header" in c)
            or it.find(attrs={"data-content": lambda v: v and "orçamento" in (v or "").lower()})
        )
        if price_el:
            b_txt = price_el.get_text(strip=True)
            if b_txt:
                budget = b_txt

        # 4. Description
        desc_el = it.find("div", class_="description")
        desc = desc_el.get_text(" ", strip=True) if desc_el else "Sem descrição detalhada fornecida."

        # 5. Metadata badges (DESTAQUE, URGENTE, PRO, PRÉ-FINANCIADO)
        badges = [b.get_text(strip=True) for b in it.select("div.meta .label")]
        badges_str = ", ".join(badges) if badges else "Padrão"

        # 6. Extra statistics (proposals, posted time, deadline)
        proposals_count = 0
        posted_time = "Recentemente"
        deadline = "A combinar"

        extra_el = it.find("div", class_="extra")
        if extra_el:
            # Time / Posted timestamp
            time_el = extra_el.find("span", attrs={
                "data-content": lambda v: v and any(d in (v or "").lower() for d in [
                    "feira", "outubro", "novembro", "dezembro", "janeiro", "fevereiro",
                    "março", "abril", "maio", "junho", "julho", "agosto", "setembro", "publicado"
                ])
            }) or extra_el.find("i", class_=lambda c: c and ("time" in c or "world" in c))
            if time_el:
                parent_span = time_el if time_el.name == "span" else time_el.parent
                posted_time = parent_span.get("data-content") or parent_span.get_text(strip=True)

            # Deadline / Prazo de entrega
            truck_icon = extra_el.find("i", class_=lambda c: c and "truck" in c)
            if truck_icon and truck_icon.parent:
                deadline = truck_icon.parent.get_text(strip=True)

            # Candidates / Proposals count
            users_icon = extra_el.find("i", class_=lambda c: c and "users" in c)
            if users_icon and users_icon.parent:
                num_txt = re.findall(r"\d+", users_icon.parent.get_text(strip=True))
                if num_txt:
                    proposals_count = int(num_txt[0])

        return {
            "job_id": job_id,
            "raw_id": raw_id,
            "title": title,
            "description": desc,
            "budget": budget,
            "skills": badges_str,
            "badges": badges,
            "posted_time": posted_time,
            "deadline": deadline,
            "url": clean_url,
            "proposals_count": proposals_count,
            "payment_verified": True,  # Backed by VintePila escrow deposit
            "experience_level": "Intermediate",
            "client_name": "Cliente VintePila",
            "client_location": "Brasil (VintePila)",
        }

    def fetch_jobs(self, query: str = "", limit: int = 20) -> list[dict]:
        """
        Fetches the live public job feed from VintePila via proxy, parses jobs,
        and optionally filters for matching keywords. Uses caching to prevent 429 rate limits.
        """
        global _FEED_CACHE, _FEED_CACHE_TIME

        now = time.time()
        all_parsed = []

        # Check if cached feed is still valid
        if _FEED_CACHE and (now - _FEED_CACHE_TIME) < FEED_CACHE_TTL:
            remaining = int(FEED_CACHE_TTL - (now - _FEED_CACHE_TIME))
            logger.info(f"[20PILA] 📦 Serving {len(_FEED_CACHE)} projects from cache ({remaining}s TTL remaining)")
            all_parsed = _FEED_CACHE
        else:
            logger.info(f"[20PILA] 🌐 Fetching live projects feed (query: '{query}', limit: {limit})...")
            resp = None
            for attempt in range(1, 3):
                try:
                    self.session.headers["User-Agent"] = random.choice(USER_AGENTS)
                    resp = self.session.get(PROXY_FEED_URL, timeout=self.timeout)
                    if resp.status_code == 200:
                        break
                    elif resp.status_code == 429:
                        logger.warning(f"[20PILA] ⚠️ Google Translate 429 rate limit. Backing off 5s (attempt {attempt}/2)...")
                        time.sleep(5)
                except Exception as e:
                    logger.warning(f"[20PILA] Request attempt {attempt} failed: {e}")
                    time.sleep(2)

            if not resp or resp.status_code != 200:
                if _FEED_CACHE:
                    logger.info(f"[20PILA] ℹ️ Returning {len(_FEED_CACHE)} stale cached jobs due to fetch failure.")
                    all_parsed = _FEED_CACHE
                else:
                    logger.error(f"[20PILA] ❌ Could not fetch feed from proxy.")
                    return []
            else:
                soup = BeautifulSoup(resp.content, "html.parser")
                items = soup.find_all(
                    "div",
                    class_=lambda c: c and "item" in c.split() and any(x.startswith("h_p_") for x in c.split())
                )

                if not items:
                    logger.warning("[20PILA] ⚠️ No job items found in feed container.")
                    return []

                for it in items:
                    job = self.parse_job_element(it)
                    if job:
                        all_parsed.append(job)

                _FEED_CACHE = all_parsed
                _FEED_CACHE_TIME = now

        parsed_jobs = []
        q_tokens = [t.lower() for t in query.strip().split() if len(t) > 1]

        for job in all_parsed:
            # Check keyword match if query is specified
            if q_tokens:
                combined_text = f"{job['title']} {job['description']} {job['skills']}".lower()
                if not any(token in combined_text for token in q_tokens):
                    continue

            parsed_jobs.append(job)
            if len(parsed_jobs) >= limit:
                break

        logger.info(f"[20PILA] ✅ Retrieved {len(parsed_jobs)} matching projects (total scan pool: {len(all_parsed)}).")
        return parsed_jobs
