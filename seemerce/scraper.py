"""
seemerce/scraper.py — Direct HTTP scraper for Seemerce freelance projects.
Scrapes server-rendered project cards via curl_cffi Chrome 124 TLS impersonation.
Auto-translates Persian content to English with preserved original text.
"""

import re
import time
import hashlib
import urllib.parse
from bs4 import BeautifulSoup
from curl_cffi import requests

from utils.translator import TextTranslator
from logger import get_logger

logger = get_logger(__name__)

BASE_URL = "https://seemerce.com"
PROJECTS_URL = "https://seemerce.com/projects/"

PERSIAN_DIGITS_MAP = str.maketrans("۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩", "01234567890123456789")

CATEGORY_TRANSLATION_MAP = {
    "نرم افزار": "Software & Programming",
    "برنامه نویسی": "Programming",
    "پروژه‌های برنامه نویسی": "Programming Projects",
    "طراحی سایت": "Web Design",
    "پروژه‌های طراحی سایت": "Web Design Projects",
    "سئو": "SEO",
    "پروژه‌های سئو": "SEO Projects",
    "دیجیتال مارکتینگ": "Digital Marketing",
    "پروژه‌های دیجیتال مارکتینگ": "Digital Marketing Projects",
    "طراحی و گرافیک": "Design & Graphics",
    "گرافیک": "Graphics",
    "پروژه‌های گرافیک": "Graphics Projects",
    "محتوا": "Content Writing",
    "پروژه‌های تولید محتوا": "Content Writing Projects",
    "ویدئو": "Video & Animation",
    "موسیقی": "Voice & Music",
    "ترجمه": "Translation",
    "دستیار مجازی": "Virtual Assistant",
    "کسب‌وکار": "Business & Engineering",
    "سایر": "Other",
}


def normalize_persian_digits(text: str) -> str:
    """Replaces Persian and Arabic digits with Western digits."""
    if not text:
        return ""
    return text.translate(PERSIAN_DIGITS_MAP)


def normalize_persian_time(text: str) -> str:
    """Normalizes Persian relative time strings (e.g. '۸ روز پیش' -> '8 days ago')."""
    if not text:
        return "Recently"
    t = normalize_persian_digits(text)
    replacements = {
        "روز پیش": "days ago",
        "ساعت پیش": "hours ago",
        "دقیقه پیش": "minutes ago",
        "ثانیه پیش": "seconds ago",
        "هفته پیش": "weeks ago",
        "ماه پیش": "months ago",
        "سال پیش": "years ago",
        "پیش": "ago",
    }
    for k, v in replacements.items():
        t = t.replace(k, v)
    return t.strip() or "Recently"


class SeemerceScraper:
    """Direct HTTP scraper for Seemerce project listings."""

    def __init__(self):
        self.session = requests.Session(impersonate="chrome124")
        self.session.headers.update({
            "User-Agent": (
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/124.0.0.0 Safari/537.36"
            ),
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,*/*;q=0.8",
            "Accept-Language": "fa,en-US;q=0.9,en;q=0.8",
            "Referer": "https://seemerce.com/projects/",
        })
        self.translator = TextTranslator()

    def fetch_jobs(self, query: str = "", limit: int = 20) -> list[dict]:
        """
        Fetches and parses project cards from Seemerce.
        Supports query-based search or defaults to main projects feed.
        """
        clean_query = query.strip()
        jobs = []

        if clean_query and clean_query.lower() not in ("all", "projects"):
            encoded = urllib.parse.quote_plus(clean_query)
            target_url = f"{PROJECTS_URL}?s={encoded}"
            logger.info(f"[SEEMERCE] 🌐 Querying Seemerce for '{clean_query}': {target_url}")
            jobs = self._scrape_url(target_url, limit=limit)

            # If search query produced 0 results, also scrape main feed and filter locally
            if not jobs:
                logger.info(f"[SEEMERCE] 🌐 Direct query produced 0 cards. Checking main projects feed...")
                all_jobs = self._scrape_url(PROJECTS_URL, limit=limit)
                q_lower = clean_query.lower()
                for j in all_jobs:
                    text_corpus = f"{j.get('title', '')} {j.get('raw_title', '')} {j.get('description', '')} {j.get('raw_description', '')} {j.get('category', '')}".lower()
                    if q_lower in text_corpus:
                        jobs.append(j)
                if not jobs and all_jobs:
                    # Provide recent projects so the channel receives live activity
                    jobs = all_jobs[:limit]
        else:
            logger.info(f"[SEEMERCE] 🌐 Fetching main Seemerce projects feed: {PROJECTS_URL}")
            jobs = self._scrape_url(PROJECTS_URL, limit=limit)

        return jobs[:limit]

    def _scrape_url(self, url: str, limit: int = 20) -> list[dict]:
        """Performs HTTP GET on target URL and extracts project cards with retry resilience."""
        for attempt in range(2):
            try:
                resp = self.session.get(url, timeout=35)
                if resp.status_code != 200:
                    logger.warning(f"[SEEMERCE] HTTP {resp.status_code} fetching {url}")
                    return []

                soup = BeautifulSoup(resp.text, "html.parser")
                cards = soup.find_all("article", class_=lambda c: c and "rgbf-project-card" in c)
                if not cards:
                    # Fallback selector in case of theme variation
                    cards = soup.find_all("article", class_=lambda c: c and ("project-card" in c or "post" in c))

                results = []
                for card in cards[:limit]:
                    try:
                        job = self._parse_card(card)
                        if job:
                            results.append(job)
                    except Exception as ex:
                        logger.debug(f"[SEEMERCE] Error parsing project card: {ex}")

                return results
            except Exception as e:
                if attempt == 0:
                    time.sleep(2.0)
                    continue
                logger.warning(f"[SEEMERCE] Request failed for {url}: {e}")
                return []
        return []

    def _parse_card(self, card) -> dict | None:
        """Parses a single HTML project card into standard normalized format."""
        # 1. Title & URL
        title_el = card.find("a", href=lambda h: h and "/projects/" in h and "/category/" not in h)
        if not title_el:
            # Fallback for heading
            h2 = card.find(["h2", "h3"], class_=lambda c: c and "title" in c)
            if h2:
                title_el = h2.find("a")

        if not title_el:
            return None

        raw_title = title_el.get_text(strip=True)
        job_url = title_el.get("href", "").strip()
        if not job_url:
            return None

        if not job_url.startswith("http"):
            job_url = urllib.parse.urljoin(BASE_URL, job_url)

        # 2. Unique Job ID
        unquoted_url = urllib.parse.unquote(job_url)
        slug_parts = [p for p in unquoted_url.strip("/").split("/") if p]
        slug = slug_parts[-1] if slug_parts else raw_title
        slug_hash = hashlib.md5(slug.encode("utf-8")).hexdigest()[:8]
        job_id = f"smc-{slug_hash}"

        # 3. Category
        cat_el = card.find("a", href=lambda h: h and "/category/" in h)
        raw_category = cat_el.get_text(strip=True) if cat_el else "عمومی"
        category = CATEGORY_TRANSLATION_MAP.get(raw_category)
        if not category:
            trans_cat, _, _ = self.translator.translate_to_english(raw_category)
            category = trans_cat or raw_category

        # 4. Description Excerpt
        desc_el = card.find("p", class_=lambda c: c and ("excerpt" in c or "desc" in c))
        if not desc_el:
            desc_el = card.find("div", class_=lambda c: c and ("excerpt" in c or "content" in c))
        raw_desc = desc_el.get_text(" ", strip=True) if desc_el else raw_title

        # 5. Budget
        budget_el = card.find("span", class_=lambda c: c and "budget" in c)
        raw_budget = budget_el.get_text(strip=True) if budget_el else ""
        if raw_budget:
            budget_norm = normalize_persian_digits(raw_budget)
            budget_norm = budget_norm.replace("٬", ",").replace("تومان", "Toman").replace("تا", "-").strip()
            budget = f"{budget_norm} (Direct Agreement)"
        else:
            budget = "Direct Agreement (Toman)"

        # 6. Proposals count
        proposals_count = 0
        muted_spans = card.find_all("span", class_=lambda c: c and "muted" in c)
        for s in muted_spans:
            text = s.get_text(strip=True)
            if "پیشنهاد" in text:
                digits = re.findall(r"\d+", normalize_persian_digits(text))
                if digits:
                    proposals_count = int(digits[0])
                break

        # 7. Posted Time
        posted_time = "Recently"
        for s in muted_spans:
            text = s.get_text(strip=True)
            if "پیشنهاد" in text:
                continue
            if any(w in text for w in ["روز", "ساعت", "دقیقه", "ثانیه", "هفته", "ماه", "سال"]) or "پیش" in text:
                posted_time = normalize_persian_time(text)
                break

        # 8. Status Badge
        status_el = card.find("span", class_=lambda c: c and "status" in c)
        raw_status = status_el.get_text(strip=True) if status_el else "در حال انجام"
        status = "In Progress / Open" if "انجام" in raw_status else raw_status

        # 9. Translate Title and Description to English
        trans_title, _, _ = self.translator.translate_to_english(raw_title)
        trans_desc, _, _ = self.translator.translate_to_english(raw_desc)

        return {
            "job_id": job_id,
            "title": trans_title or raw_title,
            "raw_title": raw_title,
            "description": trans_desc or raw_desc,
            "raw_description": raw_desc,
            "budget": budget,
            "category": category,
            "raw_category": raw_category,
            "skills": category,
            "posted_time": posted_time,
            "url": job_url,
            "proposals_count": proposals_count,
            "payment_verified": True,
            "experience_level": "Intermediate",
            "client_name": "Seemerce Client",
            "client_location": "Iran / Global",
            "status": status,
            "is_translated": True,
            "original_language": "Persian",
        }
