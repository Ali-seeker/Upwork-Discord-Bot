"""
utils/job_filter.py — Unified filtering engine based on Zain's Freelancing Client-Winning Plan.

Filters all scraped freelance jobs to deliver only high-converting, suitable starter projects:
1. Scam & Red Flag Elimination: Unpaid test work, off-platform contact/payment scams.
2. 11 Service Categories: Matches target categories (Web Dev, AI Automation, Data Analysis, Design, etc.).
3. Category-Specific Dynamic Budgets: Applies modest leeway ranges ($10–$200 max) to prevent enterprise scope.
4. Competition Shield: Enforces < 5 proposals/bids to avoid crowded bidding wars.
5. Proposal Starter Generation: Pre-populates Zain's Section 6 universal proposal template.
"""

import re
from typing import Tuple, Optional
from logger import get_logger

logger = get_logger(__name__)

# Master toggle for freelance job filters (Set to True to activate Zain's Plan Filter)
FILTER_ENABLED = True

# ==============================================================================
# 🎯 ZAIN'S FREELANCING CLIENT-WINNING PLAN (11 Service Categories)
# ==============================================================================
# HOW TO CUSTOMIZE:
# - To DISABLE a category: Change "enabled": True  ->  "enabled": False
# - To ENABLE a category:  Change "enabled": False ->  "enabled": True
# - To ADD a new category: Simply add a new dictionary block below
# - To ADJUST budgets:     Modify "min_budget" and "max_budget"
# ==============================================================================
CATEGORIES = {
    "ai_automation": {
        "enabled": True,
        "label": "AI & Workflow Automation",
        "min_budget": 25.0,
        "max_budget": 200.0,  # $150 plan + modest leeway
        "starter_price": 75,
        "delivery_time": "2 to 3 days",
        "default_approach": "analyze your workflow requirements, configure the necessary API connections/integrations, and build reliable automation steps with error handling.",
        "default_question": "which tools or platforms (e.g. Zapier, Make, custom API) are you planning to connect?",
        "keywords": [
            "ai automation", "chatbot", "chatbot setup", "workflow automation", "zapier", "make.com",
            "n8n", "openai", "chatgpt", "gpt", "llm", "langchain", "ai agent", "ai bot", "workflow",
            "integromat", "automação", "ia", "inteligencia artificial", "inteligência artificial"
        ],
    },
    "web_development": {
        "enabled": True,
        "label": "Web Development",
        "min_budget": 15.0,
        "max_budget": 150.0,  # $100 plan + modest leeway
        "starter_price": 50,
        "delivery_time": "24 to 48 hours",
        "default_approach": "inspect your current website or codebase, diagnose the exact issue or layout requirement, and implement clean, responsive fixes.",
        "default_question": "do you have admin/hosting access and any specific design references ready?",
        "keywords": [
            "website fixes", "landing page", "wordpress", "wordpress updates", "wordpress small fixes",
            "elementor", "html", "css", "javascript", "web fix", "responsive", "wix", "webflow",
            "bug fix", "frontend", "criação de site", "ajuste de site", "desarrollo web", "paginas web"
        ],
    },
    "data_analysis": {
        "enabled": True,
        "label": "Data Analysis",
        "min_budget": 15.0,
        "max_budget": 150.0,  # $100 plan + modest leeway
        "starter_price": 50,
        "delivery_time": "24 to 48 hours",
        "default_approach": "clean and normalize your source data, structure the calculations, and create an automated, easy-to-read visual dashboard.",
        "default_question": "what format is your raw data in (Excel, CSV, Google Sheets), and what key metrics do you need highlighted?",
        "keywords": [
            "excel dashboard", "spreadsheet cleanup", "data visualization", "data analysis", "power bi",
            "tableau", "data cleaning", "pivot table", "google sheets dashboard", "excel report", "pandas",
            "analytics", "dashboards", "planilha excel", "análise de dados", "analisis de datos"
        ],
    },
    "graphic_design": {
        "enabled": True,
        "label": "Graphic Design",
        "min_budget": 10.0,
        "max_budget": 75.0,   # $50 plan + modest leeway
        "starter_price": 30,
        "delivery_time": "24 hours",
        "default_approach": "review your brand aesthetic, create draft concepts, and deliver pixel-perfect, high-resolution visual assets with source files.",
        "default_question": "do you have your brand colors, logos, and target dimensions ready?",
        "keywords": [
            "graphic design", "social media post", "banner design", "banner", "simple logo", "logo design",
            "canva", "photoshop", "illustrator", "flyer", "thumbnail", "poster", "ad creatives",
            "design gráfico", "criação de logo", "diseño gráfico", "creación de logo"
        ],
    },
    "video_editing": {
        "enabled": False,
        "label": "Video Editing",
        "min_budget": 15.0,
        "max_budget": 100.0,  # $75 plan + modest leeway
        "starter_price": 40,
        "delivery_time": "24 to 48 hours",
        "default_approach": "edit your raw footage for smooth pacing, incorporate engaging captions/subtitles, sound effects, and optimize the aspect ratio for viewer retention.",
        "default_question": "how long is your raw footage, and do you have a preferred style reference or font?",
        "keywords": [
            "video editing", "short video editing", "reels editing", "reels", "youtube shorts", "shorts",
            "tiktok video", "captions", "video cuts", "premiere", "capcut", "subtitles",
            "edição de vídeo", "edicion de video", "cortes de video"
        ],
    },
    "data_entry": {
        "enabled": True,
        "label": "Data Entry & Research",
        "min_budget": 10.0,
        "max_budget": 60.0,   # $40 plan + modest leeway
        "starter_price": 25,
        "delivery_time": "24 hours",
        "default_approach": "meticulously collect, verify, and format the data according to your instructions, delivering an error-free, organized spreadsheet.",
        "default_question": "how many total entries/records are expected, and is there a template to follow?",
        "keywords": [
            "data entry", "excel data entry", "web research", "data cleanup", "copy paste", "lead list",
            "data mining", "list building", "spreadsheet entry", "typing", "entrada de dados",
            "pesquisa na web", "digitación", "captura de datos"
        ],
    },
    "virtual_assistance": {
        "enabled": True,
        "label": "Virtual Assistance",
        "min_budget": 10.0,
        "max_budget": 75.0,   # $50 plan + modest leeway
        "starter_price": 30,
        "delivery_time": "24 to 48 hours",
        "default_approach": "organize your administrative tasks, maintain clear communication, and manage your schedules or workflows reliably.",
        "default_question": "what are the primary daily tasks and your preferred working/communication hours?",
        "keywords": [
            "virtual assistant", "online research", "admin support", "admin tasks", "scheduling",
            "email handling", "customer support", "calendar management", "executive assistant", "va",
            "assistente virtual", "asistente virtual", "soporte administrativo"
        ],
    },
    "seo": {
        "enabled": True,
        "label": "SEO",
        "min_budget": 15.0,
        "max_budget": 100.0,  # $75 plan + modest leeway
        "starter_price": 45,
        "delivery_time": "24 to 48 hours",
        "default_approach": "conduct a targeted audit, identify high-intent keyword opportunities, and optimize the on-page metadata and structure.",
        "default_question": "what is your website URL, and what geographic regions or products are you prioritizing?",
        "keywords": [
            "seo audit", "keyword research", "on-page seo", "on page seo", "technical seo", "meta tags",
            "search engine optimization", "backlinks audit", "google search console", "seo",
            "auditoria seo", "pesquisa de palavras-chave", "posicionamiento web"
        ],
    },
    "content_writing": {
        "enabled": True,
        "label": "Content Writing",
        "min_budget": 10.0,
        "max_budget": 80.0,   # $60 plan + modest leeway
        "starter_price": 35,
        "delivery_time": "24 hours",
        "default_approach": "research your target topic, craft clear and engaging original copy, and format it for readability and SEO.",
        "default_question": "what is the target word count and desired brand tone (e.g. professional, conversational)?",
        "keywords": [
            "product descriptions", "short blog post", "website copy", "article writing", "content writing",
            "copywriting", "seo content", "blog writing", "article", "redação de conteúdo",
            "artigos", "redacción de artículos", "descripciones de productos"
        ],
    },
    "ecommerce": {
        "enabled": True,
        "label": "E-Commerce",
        "min_budget": 15.0,
        "max_budget": 100.0,  # $75 plan + modest leeway
        "starter_price": 40,
        "delivery_time": "24 to 48 hours",
        "default_approach": "format your product data, write compelling titles and descriptions, configure variants/SKUs, and upload the catalog cleanly.",
        "default_question": "how many products need to be listed or updated, and what e-commerce platform are you using?",
        "keywords": [
            "product listing", "shopify product upload", "woocommerce", "shopify", "product upload",
            "catalog cleanup", "store updates", "etsy listing", "amazon listing", "e-commerce",
            "cadastro de produtos", "loja virtual", "carga de productos", "tienda online"
        ],
    },
    "social_media": {
        "enabled": True,
        "label": "Social Media",
        "min_budget": 15.0,
        "max_budget": 100.0,  # $75 plan + modest leeway
        "starter_price": 45,
        "delivery_time": "2 to 3 days",
        "default_approach": "plan an engaging weekly content calendar, craft punchy hook-driven captions with relevant hashtags, and schedule posts for peak times.",
        "default_question": "which social platforms (e.g. Instagram, LinkedIn, Facebook, X) are we focusing on?",
        "keywords": [
            "social media", "social media post", "content calendar", "instagram management", "content calendars",
            "scheduling", "captions", "social media manager", "gestão de redes sociais",
            "redes sociais", "gestión de redes sociales", "community manager"
        ],
    },
}

# ==============================================================================
# RED FLAGS & SCAM PATTERNS (Section 4 Elimination Rules)
# ==============================================================================
RED_FLAG_PATTERNS = [
    # 1. Unpaid test tasks
    r"\bfree sample\b",
    r"\bunpaid test\b",
    r"\bunpaid trial\b",
    r"\bsample first\b",
    r"\btest task without pay\b",
    r"\bfree trial\b",
    r"\bdo a sample before\b",
    r"\bteste gr[áa]tis\b",
    r"\bprueba gratis\b",
    
    # 2. Off-platform contact / payment scams
    r"\btelegram\b",
    r"\bwhatsapp\b",
    r"\bwa\.me\b",
    r"\bt\.me\b",
    r"\b@gmail\.com\b",
    r"\bskype\b",
    r"\bpay outside\b",
    r"\bpay directly\b",
    r"\boff platform\b",
    r"\bpagar por fora\b",
    r"\bpagar directo\b",
    
    # 3. Disproportionate scope (massive clone apps for tiny money)
    r"\b(build|develop|create) (an? )?(entire|full|complete) clone of (uber|amazon|facebook|airbnb|tiktok|twitter)\b",
]


def check_red_flags(job: dict) -> Tuple[bool, str]:
    """
    Checks for scam, off-platform, or unpaid work red flags defined in Section 4.
    """
    text = f"{job.get('title', '')} {job.get('description', '')}".lower()
    for pattern in RED_FLAG_PATTERNS:
        m = re.search(pattern, text)
        if m:
            return False, f"Red flag detected ('{m.group(0)}')"
    return True, "No red flags detected"


def match_category(job: dict) -> Tuple[Optional[str], Optional[dict]]:
    """
    Matches a job against the active starter plan categories.
    Returns (category_key, category_info) or (None, None).
    """
    searchable_text = f"{job.get('title', '')} {job.get('skills', '')} {job.get('category', '')} {job.get('query_label', '')} {job.get('description', '')}".lower()
    
    best_cat_key = None
    best_cat_info = None
    best_score = 0

    for cat_key, info in CATEGORIES.items():
        if not info.get("enabled", True):
            continue
        
        score = 0
        for kw in info.get("keywords", []):
            if re.search(rf"\b{re.escape(kw.lower())}\b", searchable_text):
                # Title matches have higher weight
                if kw.lower() in job.get("title", "").lower():
                    score += 3
                else:
                    score += 1
        
        if score > best_score:
            best_score = score
            best_cat_key = cat_key
            best_cat_info = info

    if best_score > 0:
        return best_cat_key, best_cat_info
    return None, None


def check_category_budget(budget_val, cat_info: dict) -> Tuple[bool, str]:
    """
    Validates that the project budget fits Zain's starter plan with modest leeway.
    If numeric numbers are found:
      - Rejects if ceiling > cat_info['max_budget'] (e.g. enterprise > $150–$200)
      - Rejects if ceiling < $8 (micro-dust / unviable)
    If budget is not specified / negotiable: passes if scope is small/manageable.
    """
    if not budget_val or str(budget_val).strip() in ("", "None", "null"):
        return True, "Budget not specified (scope evaluation applies)"

    raw_str = str(budget_val).strip()
    if raw_str.lower() in ("negotiable", "a combinar", "a convenir", "to be discussed"):
        return True, f"Budget negotiable ('{raw_str}')"

    # Normalize thousands separator
    cleaned = re.sub(r"(\d+),(\d{3})", r"\1\2", raw_str)
    numbers = [float(n) for n in re.findall(r"\b\d+(?:\.\d+)?\b", cleaned)]
    if not numbers:
        return True, f"Non-numeric budget ('{raw_str}')"

    max_amount = max(numbers)
    max_allowed = cat_info.get("max_budget", 150.0)

    if max_amount > max_allowed:
        return False, f"Budget ${max_amount:.2f} exceeds {cat_info['label']} ceiling of ${max_allowed:.2f}"

    if max_amount < 8.0:
        return False, f"Budget ${max_amount:.2f} is below minimum viable rate of $8"

    return True, f"Budget ${max_amount:.2f} within range for {cat_info['label']} (Max ${max_allowed:.2f})"


def check_proposals(job: dict) -> Tuple[bool, str]:
    """
    Validates that the project has fewer than 5 proposals / bids (< 5).
    """
    raw_val = None
    for key in (
        "proposals_count",
        "proposal_count",
        "total_applicants",
        "bids_count",
        "quotes_count",
        "total_proposals",
        "totalBids",
    ):
        if key in job and job[key] not in (None, ""):
            raw_val = job[key]
            break

    if raw_val is None:
        return True, "Proposals count not specified by platform"

    if isinstance(raw_val, (int, float)):
        count = int(raw_val)
    else:
        s = str(raw_val).strip().lower()
        if any(p in s for p in ("less than 5", "no quote", "no proposal", "no bid", "0 proposals", "0 bids")):
            count = 0
        elif any(p in s for p in ("5 to 10", "10 to 15", "15 to 20", "20 to 50", "50+")):
            return False, f"Proposals '{raw_val}' >= 5 (Bidding war)"
        else:
            nums = re.findall(r"\b\d+\b", s)
            if nums:
                count = int(nums[0])
            else:
                return True, f"Proposals unparseable ('{raw_val}')"

    if count < 5:
        return True, f"Proposals {count} < 5 (Low competition)"
    return False, f"Proposals {count} >= 5 (High competition / Bidding war)"


def check_description(job: dict) -> Tuple[bool, str]:
    """
    Validates that a non-empty, meaningful full description is present.
    """
    desc = job.get("description") or job.get("full_description") or ""
    if not desc or not isinstance(desc, str):
        return False, "Job description is missing"

    cleaned_desc = desc.strip()
    if len(cleaned_desc) < 20:
        return False, f"Job description is too short ({len(cleaned_desc)} chars)"

    lower_desc = cleaned_desc.lower()
    if lower_desc in (
        "no description",
        "no description provided.",
        "no description available.",
        "none",
        "n/a",
    ):
        return False, "Job description is a placeholder"

    return True, f"Full description present ({len(cleaned_desc)} chars)"


def generate_zain_proposal(job: dict, cat_info: dict = None) -> str:
    """
    Generates Zain's Section 6 universal proposal template, pre-filled
    with job-specific context, estimated price, delivery time, and approach.
    """
    if cat_info is None:
        cat_info = job.get("plan_category_info") or {}

    title = job.get("title", "your project").strip()
    # Clean task summary
    task_summary = title
    if len(task_summary) > 75:
        task_summary = task_summary[:72] + "..."

    approach = cat_info.get(
        "default_approach",
        "review the requirements carefully, organize clear milestone steps, and deliver high-quality, reliable results."
    )

    # Budget & Pricing
    budget_raw = job.get("budget", "")
    price = f"${cat_info.get('starter_price', 45)}"
    if budget_raw and str(budget_raw) not in ("Not specified", "Budget not specified", "0", ""):
        cleaned_b = re.sub(r"(\d+),(\d{3})", r"\1\2", str(budget_raw))
        nums = [float(n) for n in re.findall(r"\b\d+(?:\.\d+)?\b", cleaned_b)]
        if nums:
            max_n = max(nums)
            if 10 <= max_n <= 300:
                price = f"${int(max_n)}"

    delivery_time = cat_info.get("delivery_time", "24 to 48 hours")
    question = cat_info.get(
        "default_question",
        "do you have any specific guidelines, preferred deadline, or existing assets ready?"
    )

    proposal_body = (
        f"Hi,\n\n"
        f"I read your project description and can help with {task_summary}.\n\n"
        f"My approach would be to {approach} I have experience with relevant work and will focus on delivering the agreed scope clearly and reliably.\n\n"
        f"For the described scope, I can offer {price} with an estimated delivery time of {delivery_time}.\n\n"
        f"Could you clarify {question}\n\n"
        f"Best regards,\n"
        f"Zain"
    )

    return (
        "__**🎯 Zain's Tailored Proposal Starter (Section 6 Plan)**__\n"
        "> 💡 *Click code block to copy, customize, and submit:*\n"
        "```text\n"
        f"{proposal_body}\n"
        "```"
    )


def is_job_eligible(job: dict, platform: str = "") -> Tuple[bool, str]:
    """
    Evaluates whether a scraped job matches Zain's Freelancing Client-Winning Plan:
    1. Scam & Red Flag Elimination (unpaid tasks, off-platform contacts)
    2. Category Matching (11 active starter categories)
    3. Category Budget Guardrail (reasonable starter budget with modest leeway)
    4. Competition Shield (Proposals < 5)
    5. Substantive Description & Scope
    """
    if not FILTER_ENABLED:
        return True, "Filter temporarily paused (all jobs pass)"

    p_name = platform.lower() if platform else "freelance"
    # Social post extractors don't use strict freelance marketplace budget/proposal filters
    if p_name in ("facebook", "threads"):
        return True, "Social platform bypass"

    # Layer 1: Red Flag Check
    red_flag_ok, red_flag_reason = check_red_flags(job)
    if not red_flag_ok:
        return False, red_flag_reason

    # Layer 2: Category Matcher
    cat_key, cat_info = match_category(job)
    if not cat_key:
        return False, "Job does not match any of the 11 active starter plan categories"

    # Layer 3: Category Budget Check
    budget_ok, budget_reason = check_category_budget(job.get("budget"), cat_info)
    if not budget_ok:
        return False, budget_reason

    # Layer 4: Competition Check (Proposals < 5)
    prop_ok, prop_reason = check_proposals(job)
    if not prop_ok:
        return False, prop_reason

    # Layer 5: Description Check
    desc_ok, desc_reason = check_description(job)
    if not desc_ok:
        return False, desc_reason

    # Annotate job with matched category & pre-generated Zain proposal starter
    job["plan_category"] = cat_info["label"]
    job["plan_category_key"] = cat_key
    job["plan_category_info"] = cat_info
    job["proposal_starter"] = generate_zain_proposal(job, cat_info)

    return True, f"Matched {cat_info['label']} ({budget_reason}, {prop_reason})"
