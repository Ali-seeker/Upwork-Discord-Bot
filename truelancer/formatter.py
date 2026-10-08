"""
truelancer/formatter.py — Discord embed and thread formatting for Truelancer projects.
"""

from datetime import datetime
import discord
from utils.discord_helpers import parse_posted_time, split_message

TRUELANCER_BRAND_COLOR = 0x36C5F0  # Truelancer Sky Blue


def format_truelancer_job_message(
    job: dict, is_updated: bool = False, query_label: str = ""
) -> tuple[str, discord.Embed]:
    """
    Builds a formatted Discord embed for a Truelancer project posting.
    """
    title = job.get("title", "Untitled Project")
    job_url = job.get("url", "https://www.truelancer.com")
    budget = job.get("budget", "Not specified")
    project_type = job.get("project_type", "Fixed Price")
    skills = job.get("skills", "")
    description = job.get("description", "")
    posted_time = job.get("posted_time", "")
    proposals_count = job.get("proposal_count") or job.get("proposals_count", "0")
    experience_level = job.get("experience_level", "Intermediate")
    client_name = job.get("client_name", "Truelancer Client")
    client_country = job.get("client_country") or job.get("client_location", "International")
    payment_verified = job.get("payment_verified", False)

    posted_dt, exact_posted, rel_posted = parse_posted_time(posted_time)

    desc_preview = description[:300].strip()
    if len(description) > 300:
        desc_preview += "..."

    embed = discord.Embed(
        title=title,
        url=job_url,
        description=desc_preview if desc_preview else None,
        color=TRUELANCER_BRAND_COLOR,
    )

    embed.add_field(name="Exact Posted", value=exact_posted, inline=True)
    embed.add_field(name="Relative", value=rel_posted, inline=True)
    embed.add_field(name="💰 Budget", value=budget, inline=True)

    # Compulsory: Proposals
    embed.add_field(name="📬 Proposals", value=f"📥 {proposals_count}", inline=True)

    # Compulsory: Skill Level
    embed.add_field(name="🎯 Skill Level", value=experience_level, inline=True)

    # Compulsory: Client Information
    verif_str = "💳 Deposit Verified" if payment_verified else "⚠️ Unverified"
    client_info = f"{client_country} • {verif_str}"
    embed.add_field(name="👤 Client Info", value=client_info[:1024], inline=True)

    embed.add_field(name="📁 Type", value=project_type, inline=True)

    if query_label:
        embed.add_field(name="🏷️ Keyword", value=f"`{query_label}`", inline=True)
    if job.get("plan_category"):
        embed.add_field(name="🎯 Plan Category", value=f"`{job.get('plan_category')}`", inline=True)

    if skills:
        embed.add_field(name="🛠️ Skills", value=skills[:1024], inline=False)

    footer_text = f"Truelancer • {client_country}"
    if query_label:
        footer_text += f" • {query_label}"
    embed.set_footer(text=footer_text[:2048])
    embed.timestamp = posted_dt if posted_dt else discord.utils.utcnow()

    content = "🔄 **[UPDATED]** This Truelancer project was updated!" if is_updated else ""
    return content, embed


def format_truelancer_thread_details(job: dict) -> str:
    """
    Builds the detailed discussion thread text for a Truelancer project with full, untruncated data.
    """
    title = job.get("title", "Untitled Project")
    job_url = job.get("url", "https://www.truelancer.com")
    budget = job.get("budget", "Not specified")
    project_type = job.get("project_type", "Fixed Price")
    skills = job.get("skills", "")
    description = job.get("description", "No description provided.")
    posted_time = job.get("posted_time", "")
    proposals_count = job.get("proposal_count") or job.get("proposals_count", "0")
    experience_level = job.get("experience_level", "Intermediate")
    client_name = job.get("client_name", "Truelancer Client")
    client_id = job.get("client_id", "")
    client_country = job.get("client_country", "International")
    client_location = job.get("client_location", client_country)
    work_hours = job.get("work_hours")
    hiring_type = job.get("hiring_type")
    payment_verified = job.get("payment_verified", False)
    currency = job.get("currency", "USD")

    _, exact_posted, rel_posted = parse_posted_time(posted_time)

    parts = [
        f"## 📋 [{title}]({job_url})",
        "",
        "### 📝 Full Description",
        description,
        "",
        "### 👤 Client Details",
        f"- **Client:** {client_name}",
    ]

    if client_id:
        parts.append(f"- **User ID:** {client_id}")
    parts.append(f"- **Location / Country:** {client_location}")
    parts.append(f"- **Payment / Deposit:** {'💳 Verified Deposit' if payment_verified else '⚠️ Unverified'}")

    parts.extend([
        "",
        "### 💰 Project Details & Specifications",
        f"- **Budget:** {budget}",
        f"- **Currency:** {currency}",
        f"- **Project Type:** {project_type}",
        f"- **Proposals Received:** {proposals_count}",
        f"- **Skill / Experience Level:** {experience_level}",
        f"- **Posted Exact:** {exact_posted} ({rel_posted})",
    ])

    if work_hours:
        parts.append(f"- **Estimated Work Hours:** {work_hours} hrs")
    if hiring_type:
        parts.append(f"- **Hiring Timeline:** {hiring_type}")
    if skills:
        parts.append(f"- **Required Skills:** `{skills}`")

    parts.extend([
        "",
        f"🔗 **[Open & Apply on Truelancer]({job_url})**",
    ])

    proposal = job.get("proposal_starter")
    if not proposal:
        try:
            from utils.job_filter import generate_zain_proposal
            proposal = generate_zain_proposal(job)
        except Exception:
            proposal = ""
    if proposal:
        parts.append("")
        parts.append(proposal)

    return "\n".join(parts)
