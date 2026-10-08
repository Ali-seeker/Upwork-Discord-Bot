"""
guru/formatter.py — Discord embed and thread formatting for Guru jobs.
"""

from datetime import datetime
import discord
from utils.discord_helpers import parse_posted_time, split_message

GURU_BRAND_COLOR = 0x00A6EB  # Guru Cyan/Blue


def format_guru_job_message(
    job: dict, is_updated: bool = False, query_label: str = ""
) -> tuple[str, discord.Embed]:
    """
    Builds a formatted Discord embed for a Guru job posting.
    """
    title = job.get("title", "Untitled Job")
    job_url = job.get("url", "https://www.guru.com")
    budget = job.get("budget", "Not specified")
    skills = job.get("skills", "")
    description = job.get("description", "")
    posted_time = job.get("posted_time", "Recent")
    quotes_count = job.get("quotes_count") or job.get("proposals_count", "0")
    experience_level = job.get("experience_level", "Intermediate")
    client_name = job.get("client_name", "Guru Employer")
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
        color=GURU_BRAND_COLOR,
    )

    embed.add_field(name="Exact Posted", value=exact_posted, inline=True)
    embed.add_field(name="Relative", value=rel_posted, inline=True)
    embed.add_field(name="💰 Budget/Rate", value=budget, inline=True)

    # Compulsory: Proposals
    embed.add_field(name="📬 Proposals", value=f"📥 {quotes_count}", inline=True)

    # Compulsory: Skill Level
    embed.add_field(name="🎯 Skill Level", value=experience_level, inline=True)

    # Compulsory: Client Information
    verif_str = "💳 Verified" if payment_verified else "⚠️ Unverified"
    client_info = f"{client_name} ({client_country}) • {verif_str}"
    embed.add_field(name="👤 Client Info", value=client_info[:1024], inline=True)

    if query_label:
        embed.add_field(name="🏷️ Keyword", value=f"`{query_label}`", inline=True)
    if job.get("plan_category"):
        embed.add_field(name="🎯 Plan Category", value=f"`{job.get('plan_category')}`", inline=True)

    if skills:
        embed.add_field(name="🛠️ Skills", value=skills[:1024], inline=False)

    footer_text = f"Guru • {client_country}"
    if query_label:
        footer_text += f" • {query_label}"
    embed.set_footer(text=footer_text[:2048])
    embed.timestamp = posted_dt if posted_dt else discord.utils.utcnow()

    content = "🔄 **[UPDATED]** This Guru job was updated!" if is_updated else ""
    return content, embed


def format_guru_thread_details(job: dict) -> str:
    """
    Builds a detailed Markdown message for the job's discussion thread with full, untruncated data.
    """
    title = job.get("title", "Untitled Job")
    job_url = job.get("url", "https://www.guru.com")
    description = job.get("description", "No detailed description provided.")
    budget = job.get("budget", "Not specified")
    skills = job.get("skills", "None listed")
    posted_time = job.get("posted_time", "Recent")
    quotes_count = job.get("quotes_count") or job.get("proposals_count", "0")
    experience_level = job.get("experience_level", "Intermediate")
    client_name = job.get("client_name", "Guru Employer")
    client_country = job.get("client_country") or job.get("client_location", "International")
    payment_verified = job.get("payment_verified", False)

    posted_dt, exact_posted, rel_posted = parse_posted_time(posted_time)

    lines = [
        "__**Full Job Description**__",
        "",
        description,
        "",
        "__**Client Details**__",
        f"- **Employer Name:** {client_name}",
        f"- **Location / Country:** {client_country}",
        f"- **Payment Status:** {'💳 Verified Payment' if payment_verified else '⚠️ Unverified Payment'}",
        "",
        "__**Job Details & Specifications**__",
        f"- **Budget / Rate:** {budget}",
        f"- **Quotes / Proposals Received:** {quotes_count}",
        f"- **Skill / Experience Level:** {experience_level}",
        f"- **Posted Exact:** {exact_posted} ({rel_posted})",
    ]

    if skills and skills != "None listed":
        lines.append(f"- **Skills Required:** {skills}")

    lines.append("")
    lines.append(f"🔗 **[View & Quote on Guru]({job_url})**")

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
