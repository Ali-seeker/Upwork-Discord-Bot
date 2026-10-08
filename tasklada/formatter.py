"""
tasklada/formatter.py — Discord embed and thread layout for TaskLada freelance jobs.
Rich Violet/Indigo branding theme (0x7C3AED) with comprehensive escrow & client details.
"""

from datetime import datetime, timezone
import discord
from utils.discord_helpers import parse_posted_time

TASKLADA_BRAND_COLOR = 0x7C3AED  # Rich Violet / Indigo


def format_tasklada_job_message(
    job: dict, is_updated: bool = False, query_label: str = ""
) -> tuple[str, discord.Embed]:
    """
    Builds a formatted Discord embed for a TaskLada job alert.
    """
    title = job.get("title", "Untitled TaskLada Job")
    job_url = job.get("url", "https://www.tasklada.com/jobs")
    budget = job.get("budget", "Negotiable (NGN)")
    skills = job.get("skills", "")
    description = job.get("description", "")
    posted_time = job.get("posted_time", "Recently")
    deadline = job.get("deadline", "")
    client_name = job.get("client_name", "TaskLada Client")
    client_location = job.get("client_location", "Nigeria")
    category = job.get("category", "General")
    proposals_count = job.get("proposals_count", 0)
    experience_level = job.get("experience_level", "Intermediate")
    job_type = job.get("job_type", "Project")
    matched_query = query_label or job.get("query_label", "Automation")

    posted_dt, exact_posted, rel_posted = parse_posted_time(posted_time)

    desc_preview = description[:350].strip()
    if len(description) > 350:
        desc_preview += "..."

    embed = discord.Embed(
        title=title[:256],
        url=job_url,
        description=desc_preview if desc_preview else None,
        color=TASKLADA_BRAND_COLOR,
    )

    embed.add_field(name="Exact Posted", value=exact_posted, inline=True)
    embed.add_field(name="Relative", value=rel_posted, inline=True)
    embed.add_field(name="💰 Budget", value=f"{budget}", inline=True)

    # Proposals count
    embed.add_field(
        name="📬 Proposals",
        value=f"📥 {proposals_count} Proposal{'s' if proposals_count != 1 else ''}",
        inline=True,
    )

    # Skill Level
    embed.add_field(name="🎯 Skill Level", value=f"🟡 {experience_level}", inline=True)

    # Client Info
    client_str = f"💳 Escrow Verified • {client_name} ({client_location})"
    embed.add_field(name="👤 Client Info", value=client_str[:1024], inline=True)

    if deadline and deadline != "Flexible":
        embed.add_field(name="⏱️ Deadline", value=f"⏳ {deadline}", inline=True)

    if job_type:
        embed.add_field(name="📌 Type", value=f"💼 {job_type}", inline=True)

    if matched_query:
        embed.add_field(name="🏷️ Keyword", value=f"`{matched_query}`", inline=True)
    if job.get("plan_category"):
        embed.add_field(name="🎯 Plan Category", value=f"`{job.get('plan_category')}`", inline=True)

    if category:
        embed.add_field(name="📂 Category", value=f"📁 {category}", inline=True)

    if skills and skills != category:
        embed.add_field(name="🛠️ Skills / Tags", value=skills[:1024], inline=False)

    job_id = job.get("job_id", "")
    footer_text = f"TaskLada • Online Service Marketplace • {job_id}"
    embed.set_footer(text=footer_text[:2048])
    embed.timestamp = posted_dt if posted_dt else discord.utils.utcnow()

    content = "🔄 **[UPDATED]** TaskLada project updated!" if is_updated else ""
    return content, embed


def format_tasklada_thread_details(job: dict) -> str:
    """
    Builds a comprehensive markdown report for the project discussion thread.
    Contains full un-truncated brief, client statistics, and specifications.
    """
    title = job.get("title", "Untitled TaskLada Job")
    job_url = job.get("url", "https://www.tasklada.com/jobs")
    description = job.get("description", "No description provided.")
    budget = job.get("budget", "Negotiable")
    category = job.get("category", "General")
    posted_time = job.get("posted_time", "Recently")
    deadline = job.get("deadline", "Flexible")
    job_type = job.get("job_type", "Project")
    client_name = job.get("client_name", "TaskLada Client")
    client_location = job.get("client_location", "Nigeria")
    client_spent = job.get("client_spent", "₦0.00")
    skills = job.get("skills", "")
    job_id = job.get("job_id", "")
    proposals_count = job.get("proposals_count", 0)

    lines = [
        f"## 📋 {title}",
        f"**Platform:** TaskLada Online Service Marketplace",
        f"**Job ID:** `{job_id}`",
        f"**Category:** {category}",
        f"**Job Type:** {job_type}",
        f"**Proposals:** {proposals_count} submitted",
        f"**Budget / Rate:** {budget}",
        f"**Deadline / Send Before:** {deadline}",
        f"**Client Profile:** {client_name} ({client_location}) • Total Platform Spent: {client_spent}",
        f"**Posted Date:** {posted_time}",
        f"**Direct Job URL:** {job_url}",
    ]

    if skills:
        lines.append(f"**Required Skills:** {skills}")

    lines.extend([
        "",
        "---",
        "### 📝 Full Project Description",
        description,
        "",
        "---",
        "### 📌 How to Apply on TaskLada",
        f"1. Open the project page: [View on TaskLada]({job_url})",
        "2. Submit your proposal and milestone delivery details directly via TaskLada's escrow client system.",
    ])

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
