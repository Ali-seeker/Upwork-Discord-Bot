"""
seemerce/formatter.py — Discord embed and thread layout for Seemerce freelance projects.
Emerald/Teal branding theme (0x0D9488) with auto-translated English and preserved Persian brief.
"""

from datetime import datetime, timezone
import discord
from utils.discord_helpers import parse_posted_time

SEEMERCE_BRAND_COLOR = 0x0D9488  # Emerald / Teal


def format_seemerce_job_message(
    job: dict, is_updated: bool = False, query_label: str = ""
) -> tuple[str, discord.Embed]:
    """
    Builds a formatted Discord embed for a Seemerce project alert.
    """
    title = job.get("title", "Untitled Seemerce Project")
    job_url = job.get("url", "https://seemerce.com/projects/")
    budget = job.get("budget", "Direct Agreement (Toman)")
    skills = job.get("skills", "")
    description = job.get("description", "")
    posted_time = job.get("posted_time", "Recently")
    client_name = job.get("client_name", "Seemerce Client")
    client_location = job.get("client_location", "Iran / Global")
    category = job.get("category", "General")
    proposals_count = job.get("proposals_count", 0)
    experience_level = job.get("experience_level", "Intermediate")
    matched_query = query_label or job.get("query_label", "Automation")
    status = job.get("status", "In Progress / Open")

    posted_dt, exact_posted, rel_posted = parse_posted_time(posted_time)

    desc_preview = description[:350].strip()
    if len(description) > 350:
        desc_preview += "..."

    embed = discord.Embed(
        title=title[:256],
        url=job_url,
        description=desc_preview if desc_preview else None,
        color=SEEMERCE_BRAND_COLOR,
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
    client_str = f"💳 Direct Client • {client_name} ({client_location})"
    embed.add_field(name="👤 Client Info", value=client_str[:1024], inline=True)

    if status:
        embed.add_field(name="📌 Status", value=f"🟢 {status}", inline=True)

    if matched_query:
        embed.add_field(name="🏷️ Keyword", value=f"`{matched_query}`", inline=True)
    if job.get("plan_category"):
        embed.add_field(name="🎯 Plan Category", value=f"`{job.get('plan_category')}`", inline=True)

    if category:
        embed.add_field(name="📂 Category", value=f"📁 {category}", inline=True)

    if skills and skills != category:
        embed.add_field(name="🛠️ Skills / Tags", value=skills[:1024], inline=False)

    job_id = job.get("job_id", "")
    footer_text = f"Seemerce • Direct Freelance Marketplace • {job_id}"
    embed.set_footer(text=footer_text[:2048])
    embed.timestamp = posted_dt if posted_dt else discord.utils.utcnow()

    content = "🔄 **[UPDATED]** Seemerce project updated!" if is_updated else ""
    return content, embed


def format_seemerce_thread_details(job: dict) -> str:
    """
    Builds a comprehensive markdown report for the project discussion thread.
    Contains full translated English brief, original Persian brief, and project specs.
    """
    title = job.get("title", "Untitled Seemerce Project")
    raw_title = job.get("raw_title", "")
    job_url = job.get("url", "https://seemerce.com/projects/")
    description = job.get("description", "No description provided.")
    raw_description = job.get("raw_description", "")
    budget = job.get("budget", "Direct Agreement (Toman)")
    category = job.get("category", "General")
    raw_category = job.get("raw_category", "")
    posted_time = job.get("posted_time", "Recently")
    client_name = job.get("client_name", "Seemerce Client")
    client_location = job.get("client_location", "Iran / Global")
    status = job.get("status", "In Progress / Open")
    job_id = job.get("job_id", "")
    proposals_count = job.get("proposals_count", 0)

    lines = [
        f"## 📋 {title}",
        f"**Platform:** Seemerce Direct Freelance Marketplace",
        f"**Job ID:** `{job_id}`",
        f"**Category:** {category}" + (f" ({raw_category})" if raw_category and raw_category != category else ""),
        f"**Status:** 🟢 {status}",
        f"**Proposals:** {proposals_count} submitted",
        f"**Budget / Rate:** {budget}",
        f"**Client:** {client_name} • {client_location}",
        f"**Posted:** {posted_time}",
        f"**Direct URL:** {job_url}",
        "",
        "---",
        "### 🌐 Project Description (English Translation)",
        description,
        "",
    ]

    if raw_description and raw_description != description:
        lines.extend([
            "---",
            "### 🇮🇷 متن اصلی پروژه (Original Persian Brief)",
            f"**عنوان پروژه:** {raw_title}",
            raw_description,
            "",
        ])

    lines.extend([
        "---",
        "### 📌 How to Apply on Seemerce",
        f"1. Navigate to the project page: [View on Seemerce]({job_url})",
        "2. Submit your proposal and milestones directly via the Seemerce client portal.",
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
