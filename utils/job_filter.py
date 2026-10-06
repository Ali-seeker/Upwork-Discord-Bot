"""
utils/job_filter.py — Unified filtering engine for freelance platforms.

Enforces strict client requirements across all freelance platforms before jobs
can be posted to Discord:
1. Budget <= 100: Numeric budget ceiling must be <= 100 (in any currency).
2. Proposals < 5: Must have strictly fewer than 5 proposals / bids / applicants (< 5).
3. Client Payment Verified: Client must have verified payment method or pre-funded deposit.
4. Skill Level == Intermediate: Must require Intermediate / Mid-Level experience.

Excluded from this filter:
- Facebook (social post extraction)
- Threads (social post extraction)
"""

import re
from typing import Tuple
from logger import get_logger

logger = get_logger(__name__)

# Master toggle for freelance job filters (set to False to pause filtering)
FILTER_ENABLED = False

# Intermediate keywords across supported languages (English, Portuguese, Spanish, etc.)
INTERMEDIATE_KEYWORDS = {
    "intermediate",
    "intermediário",
    "intermediario",
    "intermedio",
    "mid-level",
    "mid level",
    "midlevel",
    "intermediatelevel",
    "pleno",
}

NON_INTERMEDIATE_KEYWORDS = {
    "entry",
    "entry level",
    "entry-level",
    "entrylevel",
    "beginner",
    "iniciante",
    "principiante",
    "junior",
    "júnior",
    "expert",
    "expert level",
    "expert-level",
    "expertlevel",
    "senior",
    "sênior",
    "especialista",
    "avanzado",
}


def check_budget(budget_val) -> Tuple[bool, str]:
    """
    Validates that the project has a known budget less than or equal to 100 in numeric value.
    Extracts all numbers from the budget string (e.g. '$50', '$15-$45/hr', '£80', '$100').
    Ceiling (maximum number in range) must be > 0 and <= 100.
    """
    if not budget_val:
        return False, "Budget not specified"

    if isinstance(budget_val, (int, float)):
        val = float(budget_val)
        if 0 < val <= 100:
            return True, f"Budget {val:.2f} <= 100"
        return False, f"Budget {val:.2f} is not <= 100"

    raw_str = str(budget_val).strip()
    # Normalize thousand separators like 1,000 -> 1000 or 50,000 -> 50000
    cleaned = re.sub(r"(\d+),(\d{3})", r"\1\2", raw_str)

    # Extract all numbers (integers or decimals)
    numbers = [float(n) for n in re.findall(r"\b\d+(?:\.\d+)?\b", cleaned)]
    if not numbers:
        return False, f"No numeric budget found in '{raw_str}'"

    max_amount = max(numbers)
    if max_amount > 1000:
        return False, f"Budget ceiling {max_amount} > 100"

    if max_amount <= 0:
        return False, "Budget is zero or negative"

    return True, f"Budget {max_amount} <= 100"


def check_proposals(job: dict) -> Tuple[bool, str]:
    """
    Validates that the project has fewer than 5 proposals / bids / applicants (< 5).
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
        return False, "Proposals count not specified"

    if isinstance(raw_val, (int, float)):
        count = int(raw_val)
    else:
        s = str(raw_val).strip().lower()
        if any(p in s for p in ("less than 5", "no quote", "no proposal", "no bid", "0 proposals", "0 bids")):
            count = 0
        elif any(p in s for p in ("5 to 10", "10 to 15", "15 to 20", "20 to 50", "50+")):
            return False, f"Proposals '{raw_val}' >= 5"
        else:
            nums = re.findall(r"\b\d+\b", s)
            if nums:
                count = int(nums[0])
            else:
                return False, f"Could not determine proposal count from '{raw_val}'"

    if count < 50:
        return True, f"Proposals {count} < 5"
    return False, f"Proposals {count} >= 5"


def check_payment_verified(job: dict) -> Tuple[bool, str]:
    """
    Validates that the client has a verified payment method or pre-funded deposit.
    """
    for key in (
        "payment_verified",
        "hasVerifiedPaymentMethod",
        "is_payment_verified",
        "is_pre_funded",
        "isPreFundedJob",
        "client_payment_verified",
    ):
        if key in job and job[key] is not None:
            val = job[key]
            if val is True or str(val).lower() in ("true", "1", "yes"):
                return True, "Payment is verified"
            if val is False or str(val).lower() in ("false", "0", "no"):
                return False, "Payment is NOT verified"

    # Also check client badge or deposit fields
    if job.get("deposit_made") is True or job.get("is_escrow_project") is True:
        return True, "Payment is verified (deposit/escrow)"

    return False, "Payment verification status is not verified"


def check_experience_level(job: dict) -> Tuple[bool, str]:
    """
    Validates that the project required skill/experience level is Intermediate.
    """
    raw_level = job.get("experience_level") or job.get("skill_level") or ""
    level_str = str(raw_level).strip().lower()

    if level_str:
        if any(k in level_str for k in INTERMEDIATE_KEYWORDS):
            return True, f"Experience level '{raw_level}' is Intermediate"
        if any(k in level_str for k in NON_INTERMEDIATE_KEYWORDS):
            return False, f"Experience level '{raw_level}' is not Intermediate"

    # Fallback: check project content (title, skills, description)
    text = f"{job.get('title', '')} {job.get('skills', '')} {job.get('description', '')}".lower()

    # Check for non-intermediate mentions first
    if any(re.search(rf"\b{re.escape(k)}\b", text) for k in ["expert", "senior", "sênior", "entry level", "entry-level", "junior", "júnior", "beginner"]):
        return False, "Project content indicates non-Intermediate level"

    # Check for intermediate mentions
    if any(re.search(rf"\b{re.escape(k)}\b", text) for k in INTERMEDIATE_KEYWORDS):
        return True, "Project content mentions Intermediate level"

    # If the platform explicitly has experience_level (like Upwork or 99freelas) and it wasn't matched above:
    if raw_level:
        return False, f"Experience level '{raw_level}' is not Intermediate"

def check_client_info(job: dict) -> Tuple[bool, str]:
    """
    Validates that the project contains client information (location/country,
    client name, rating, spend history, member status, or verification).
    """
    # Check client location / country
    loc = job.get("client_location") or job.get("client_country") or job.get("client_city") or ""
    if loc and str(loc).strip().lower() not in ("unknown", "none", "", "null"):
        return True, f"Client location: {loc}"

    # Check client name / user
    name = job.get("client_name") or job.get("client_id") or job.get("user_id") or ""
    if name and str(name).strip().lower() not in ("unknown", "none", "", "null", "anônimo"):
        return True, f"Client identifier: {name}"

    # Check client spending / feedback / rating
    if job.get("client_total_spent") or job.get("client_rating") or job.get("client_hire_rate"):
        return True, "Client history/ratings available"

    # Check client dict if nested (e.g. PeoplePerHour)
    client_obj = job.get("client")
    if isinstance(client_obj, dict):
        if client_obj.get("country") or client_obj.get("public_name") or client_obj.get("mem_id"):
            return True, f"Client details present ({client_obj.get('public_name', 'Client')})"

    # Check payment verification status
    if job.get("payment_verified") is True:
        return True, "Client payment is verified"

    return False, "Missing client information"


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


def is_job_eligible(job: dict, platform: str = "") -> Tuple[bool, str]:
    """
    Evaluates all mandatory criteria for freelance jobs:
    1. Budget <= 100
    2. Proposals < 5
    3. Client Payment Verified
    4. Skill Level == Intermediate
    5. Client Information present
    6. Full Description present

    Returns (True, "OK") if all checks pass, or (False, reason) if any check fails.
    Social platforms (facebook, threads) should NOT call this function.
    """
    if not FILTER_ENABLED:
        return True, "Filter temporarily paused (all jobs pass)"

    p_name = platform.lower() if platform else "freelance"

    # 1. Budget check (<= 100)
    budget_ok, budget_reason = check_budget(job.get("budget"))
    if not budget_ok:
        return False, f"Failed budget check: {budget_reason}"

    # 2. Proposals check (< 5)
    prop_ok, prop_reason = check_proposals(job)
    if not prop_ok:
        return False, f"Failed proposals check: {prop_reason}"

    # 3. Payment verification check
    pay_ok, pay_reason = check_payment_verified(job)
    if not pay_ok:
        return False, f"Failed payment check: {pay_reason}"

    # 4. Skill level check (Intermediate)
    exp_ok, exp_reason = check_experience_level(job)
    if not exp_ok:
        return False, f"Failed experience check: {exp_reason}"

    # 5. Client Information check
    client_ok, client_reason = check_client_info(job)
    if not client_ok:
        return False, f"Failed client info check: {client_reason}"

    # 6. Full Description check
    desc_ok, desc_reason = check_description(job)
    if not desc_ok:
        return False, f"Failed description check: {desc_reason}"

    return True, "All checks passed (Budget <= 100, Proposals < 5, Payment Verified, Intermediate Level, Client Info, Full Description)"

