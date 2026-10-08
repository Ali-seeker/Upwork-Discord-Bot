"""
upwork/formatter.py — Discord embed and thread formatting for Upwork jobs.
"""

from datetime import datetime
import discord
from utils.discord_helpers import format_relative_time, parse_posted_time, split_message


def build_job_url(ciphertext: str) -> str:
    """Build the Upwork job URL from its ciphertext identifier."""
    return f"https://www.upwork.com/jobs/{ciphertext}"


def format_job_message(
    job: dict, details: dict = None, is_updated: bool = False, query_label: str = ""
) -> tuple[str, discord.Embed]:
    """
    Build a formatted Discord message for a new Upwork job posting.

    Args:
        job: Parsed job dictionary from parse_job()
        details: Optional full details dictionary from fetch_job_details()
        is_updated: Whether this job was updated by client
        query_label: Keyword or search label that matched this job

    Returns:
        A tuple of (content_text, embed) to send to Discord.
    """
    title = job.get("title", "Untitled Job")
    ciphertext = job.get("ciphertext", "")
    job_url = build_job_url(ciphertext) if ciphertext else ""
    posted_time = job.get("posted_time", "")
    budget = job.get("budget", "Not specified")
    skills = job.get("skills", "")
    description = job.get("description", "")
    experience_level = job.get("experience_level", "Not specified")

    posted_dt, exact_posted, rel_posted = parse_posted_time(posted_time)

    desc_preview = description[:300].strip()
    if len(description) > 300:
        desc_preview += "..."

    level_lower = experience_level.lower()
    if "entry" in level_lower:
        color = 0x2ECC71  # Green
    elif "intermediate" in level_lower:
        color = 0x3498DB  # Blue
    elif "expert" in level_lower:
        color = 0xF39C12  # Gold/Orange
    else:
        color = 0x14A800  # Upwork brand green

    embed = discord.Embed(
        title=title,
        url=job_url if job_url else None,
        description=desc_preview if desc_preview else None,
        color=color,
    )

    embed.add_field(name="Exact Posted", value=exact_posted, inline=True)
    embed.add_field(name="Relative", value=rel_posted, inline=True)
    embed.add_field(name="💰 Budget/Rate", value=budget, inline=True)
    
    # Compulsory: Proposals
    proposals = job.get("total_applicants") or job.get("proposals_count") or (details.get("total_applicants") if details else None)
    prop_str = f"📥 {proposals}" if proposals is not None else "📥 0"
    embed.add_field(name="📬 Proposals", value=prop_str, inline=True)

    # Compulsory: Skill Level
    embed.add_field(name="🎯 Skill Level", value=experience_level, inline=True)

    # Compulsory: Client Information
    client_loc = job.get("client_location") or (details.get("client_location") if details else "") or "International"
    is_verified = job.get("payment_verified") or (details.get("payment_verified") if details else False)
    verif_str = "💳 Verified" if is_verified else "⚠️ Unverified"
    client_info = f"📍 {client_loc} • {verif_str}"
    client_spent = job.get("client_total_spent") or (details.get("client_total_spent") if details else 0)
    if client_spent and client_spent > 0:
        client_info += f" • ${client_spent:,.0f} spent"
    embed.add_field(name="👤 Client Info", value=client_info[:1024], inline=True)

    if query_label:
        embed.add_field(name="🏷️ Keyword", value=f"`{query_label}`", inline=True)
    if job.get("plan_category"):
        embed.add_field(name="🎯 Plan Category", value=f"`{job.get('plan_category')}`", inline=True)

    if skills:
        embed.add_field(name="🛠️ Skills", value=skills[:1024], inline=False)

    footer_text = f"Upwork • {client_loc}"
    if query_label:
        footer_text += f" • {query_label}"
    embed.set_footer(text=footer_text[:2048])
    embed.timestamp = posted_dt if posted_dt else discord.utils.utcnow()

    content = (
        "🔄 **[UPDATED]** This job has been updated by the client!"
        if is_updated
        else ""
    )

    return content, embed


def format_thread_details(details: dict, job: dict) -> str:
    """
    Build a detailed message for the job thread with full, untruncated information.
    """
    details = details or {}
    ciphertext = job.get("ciphertext", "")
    job_url = build_job_url(ciphertext) if ciphertext else ""

    description = details.get("description") or job.get(
        "description", "No description available."
    )

    location = details.get("client_location") or job.get("client_location", "Unknown")
    member_since = details.get("client_member_since") or job.get("client_member_since", "")
    if member_since:
        try:
            clean = member_since.replace("Z", "+00:00")
            dt = datetime.fromisoformat(clean)
            member_since = dt.strftime("%b %Y")
        except (ValueError, TypeError):
            pass

    total_spent = details.get("client_total_spent") or job.get("client_total_spent", 0)
    spent_str = f"${total_spent:,.2f}" if total_spent else "$0"
    total_jobs = details.get("client_total_jobs") or job.get("client_total_jobs", 0)
    hire_rate = details.get("client_hire_rate") or job.get("client_hire_rate", 0)
    rating = details.get("client_rating") or job.get("client_rating", 0)
    rating_str = f"⭐ {rating}/5" if rating else "No rating yet"
    is_verified = details.get("payment_verified") if "payment_verified" in details else job.get("payment_verified", False)
    payment = "💳 Verified Payment Method" if is_verified else "⚠️ Unverified Payment Method"

    job_type = details.get("job_type") or job.get("job_type", "Not specified")
    budget = details.get("budget") or job.get("budget", "Not specified")
    duration = details.get("project_duration") or job.get("project_duration", "Not specified")
    level = details.get("experience_level") or job.get(
        "experience_level", "Not specified"
    )
    category = details.get("category") or job.get("category", "Not specified")
    applicants = details.get("total_applicants") or job.get("total_applicants") or job.get("proposals_count", 0)
    hired = details.get("total_hired") or job.get("total_hired", 0)
    skills = details.get("skills") or job.get("skills", "")

    lines = []

    # Section 1: Full Job Description (UNTRUNCATED)
    lines.append("__**Full Job Description**__")
    lines.append("")
    lines.append(description)
    lines.append("")

    # Section 2: Complete Client Details
    client_lines = []
    if location and location != "Unknown":
        client_lines.append(f"- **Location / Country:** {location}")
    if member_since and member_since != "Unknown":
        client_lines.append(f"- **Member Since:** {member_since}")
    if total_spent and total_spent > 0:
        client_lines.append(f"- **Total Spent:** {spent_str}")
    if total_jobs and total_jobs > 0:
        client_lines.append(f"- **Total Jobs Posted:** {total_jobs}")
        client_lines.append(f"- **Hire Rate:** {hire_rate}%")
    if rating:
        client_lines.append(f"- **Client Rating:** {rating_str}")
    client_lines.append(f"- **Payment Status:** {payment}")

    lines.append("__**Client Details**__")
    lines.extend(client_lines)
    lines.append("")

    # Section 3: Complete Job Details
    job_lines = []
    posted_time = job.get("posted_time", "")
    if posted_time:
        posted_dt, exact_posted, rel_posted = parse_posted_time(posted_time)
        job_lines.append(f"- **Posted Exact:** {exact_posted} ({rel_posted})")
    if budget and budget not in ("Not specified", "Budget not specified"):
        job_lines.append(f"- **Budget / Rate:** {budget}")
    job_lines.append(f"- **Proposals Received:** {applicants}")
    if level and level != "Not specified":
        job_lines.append(f"- **Skill / Experience Level:** {level}")
    if job_type and job_type != "Not specified":
        job_lines.append(f"- **Job Type:** {job_type}")
    if duration and duration != "Not specified":
        job_lines.append(f"- **Duration / Workload:** {duration}")
    if category and category != "Not specified":
        job_lines.append(f"- **Category:** {category}")
    if hired:
        job_lines.append(f"- **Freelancers Hired:** {hired}")
    if skills:
        job_lines.append(f"- **Skills Required:** {skills}")

    lines.append("__**Job Details & Specifications**__")
    lines.extend(job_lines)
    lines.append("")

    if job_url:
        lines.append(f"🔗 **[Apply on Upwork]({job_url})**")

    proposal = job.get("proposal_starter")
    if not proposal:
        try:
            from utils.job_filter import generate_zain_proposal
            proposal = generate_zain_proposal(job)
        except Exception:
            proposal = ""
    if proposal:
        lines.append("")
        lines.append(proposal)

    return "\n".join(lines)
