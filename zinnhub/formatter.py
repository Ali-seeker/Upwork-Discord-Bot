"""
zinnhub/formatter.py — Discord embed and thread layout for Zinn Hub freelance projects.
"""

from datetime import datetime, timezone
import discord
from utils.discord_helpers import parse_posted_time

ZINNHUB_BRAND_COLOR = 0x6366F1  # Zinn Hub Indigo/Purple


def format_zinnhub_job_message(
    job: dict, is_updated: bool = False, query_label: str = ""
) -> tuple[str, discord.Embed]:
    """
    Builds a formatted Discord embed for a Zinn Hub project posting alert.
    """
    title = job.get("title", "Untitled Zinn Hub Project")
    job_url = job.get("url", "https://zinnhub.com/projects/")
    budget = job.get("budget", "Not specified")
    skills = job.get("skills", "Automation")
    description = job.get("description", "")
    posted_time = job.get("posted_time", "Recently")
    client_name = job.get("client_name", "Zinn Hub Client")
    client_company = job.get("client_company", "")
    payment_verified = job.get("payment_verified", True)
    proposals_count = job.get("proposals_count", 0)
    experience_level = job.get("experience_level", "Intermediate")
    tier = job.get("tier", "Standard")
    matched_query = query_label or job.get("query_label", "Automation")

    posted_dt, exact_posted, rel_posted = parse_posted_time(posted_time)

    desc_preview = description[:350].strip()
    if len(description) > 350:
        desc_preview += "..."

    embed = discord.Embed(
        title=title[:256],
        url=job_url,
        description=desc_preview if desc_preview else None,
        color=ZINNHUB_BRAND_COLOR,
    )

    embed.add_field(name="Exact Posted", value=exact_posted, inline=True)
    embed.add_field(name="Relative", value=rel_posted, inline=True)
    embed.add_field(name="💰 Budget", value=budget, inline=True)

    # Compulsory: Proposals
    embed.add_field(name="📬 Proposals", value=f"📥 {proposals_count} proposals", inline=True)

    # Compulsory: Skill Level
    level_display = f"🟡 {experience_level} ({tier})" if tier else experience_level
    embed.add_field(name="🎯 Skill Level", value=level_display, inline=True)

    # Compulsory: Client Information
    client_str = client_name
    if client_company:
        client_str += f" ({client_company})"
    client_str += " • 💳 Verified" if payment_verified else " • ⚠️ Unverified"
    embed.add_field(name="👤 Client Info", value=client_str[:1024], inline=True)

    if matched_query:
        embed.add_field(name="🏷️ Keyword", value=f"`{matched_query}`", inline=True)
    if job.get("plan_category"):
        embed.add_field(name="🎯 Plan Category", value=f"`{job.get('plan_category')}`", inline=True)

    if skills:
        embed.add_field(name="🛠️ Skills / Category", value=skills[:1024], inline=False)

    job_id = job.get("job_id", "")
    footer_text = f"Zinn Hub • Project ID: {job_id}"
    embed.set_footer(text=footer_text[:2048])
    embed.timestamp = posted_dt if posted_dt else discord.utils.utcnow()

    content = "🔄 **[UPDATED]** Zinn Hub project updated!" if is_updated else ""
    return content, embed


def format_zinnhub_thread_details(job: dict) -> str:
    """
    Builds a detailed Markdown message for the project's discussion thread with full, untruncated data.
    """
    title = job.get("title", "Untitled Zinn Hub Project")
    job_url = job.get("url", "https://zinnhub.com/projects/")
    description = job.get("description", "No description provided.")
    budget = job.get("budget", "Not specified")
    skills = job.get("skills", "None specified")
    posted_time = job.get("posted_time", "Recently")
    client_name = job.get("client_name", "Zinn Hub Client")
    client_company = job.get("client_company", "N/A")
    client_location = job.get("client_location", "London, UK / Global")
    payment_verified = job.get("payment_verified", True)
    proposals_count = job.get("proposals_count", 0)
    experience_level = job.get("experience_level", "Intermediate")
    tier = job.get("tier", "Standard")
    matched_query = job.get("query_label", "Automation")
    job_id = job.get("job_id", "N/A")

    _, exact_posted, rel_posted = parse_posted_time(posted_time)

    lines = [
        f"## 🌐 [{title}]({job_url})",
        "",
        "### 👤 Client Profile",
        f"- **Client Name:** {client_name}",
        f"- **Company / Organization:** {client_company if client_company else 'Individual Buyer'}",
        f"- **Location / Base:** {client_location}",
        f"- **Payment Status:** {'💳 Verified (Funds in Escrow / Platform Deposit)' if payment_verified else '⚠️ Unverified'}",
        "",
        "### 📋 Project Specifications",
        f"- **Budget / Compensation:** {budget}",
        f"- **Proposals / Applicants:** {proposals_count} proposals",
        f"- **Required Experience Level:** {experience_level} ({tier} Tier)",
        f"- **Project Categories / Skills:** {skills}",
        f"- **Platform Project ID:** `{job_id}`",
        f"- **Matched Keyword Filter:** `{matched_query}`",
        f"- **Posted Time:** {exact_posted} ({rel_posted})",
        "",
        "### 📝 Full Project Description",
        description,
        "",
        f"👉 [**Apply / View Project on Zinn Hub**]({job_url})",
    ]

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
