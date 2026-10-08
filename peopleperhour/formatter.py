"""
peopleperhour/formatter.py — Discord embed and thread formatting for PeoplePerHour jobs.
"""

from datetime import datetime
import discord
from utils.discord_helpers import parse_posted_time, split_message

PPH_BRAND_COLOR = 0xFF6200  # PeoplePerHour Brand Orange


def format_pph_job_message(
    job: dict, is_updated: bool = False, query_label: str = ""
) -> tuple[str, discord.Embed]:
    """
    Builds a formatted Discord embed for a PeoplePerHour job posting.
    """
    title = job.get("title", "Untitled Job")
    job_url = job.get("url", "https://www.peopleperhour.com")
    budget = job.get("budget", "Not specified")
    project_type = job.get("project_type", "Fixed Price")
    skills = job.get("skills", "")
    description = job.get("description", "")
    posted_time = job.get("posted_time", "")
    proposal_count = job.get("proposal_count") or job.get("proposals_count", "0")
    experience_level = job.get("experience_level", "Intermediate")
    client_name = job.get("client_name", "PPH Client")
    client_country = job.get("client_country", "International")
    payment_verified = job.get("payment_verified", False)

    posted_dt, exact_posted, rel_posted = parse_posted_time(posted_time)

    desc_preview = description[:300].strip()
    if len(description) > 300:
        desc_preview += "..."

    embed = discord.Embed(
        title=title,
        url=job_url,
        description=desc_preview if desc_preview else None,
        color=PPH_BRAND_COLOR,
    )

    embed.add_field(name="Exact Posted", value=exact_posted, inline=True)
    embed.add_field(name="Relative", value=rel_posted, inline=True)
    embed.add_field(name="💰 Budget", value=budget, inline=True)

    # Compulsory: Proposals
    embed.add_field(name="📬 Proposals", value=f"📥 {proposal_count}", inline=True)

    # Compulsory: Skill Level
    embed.add_field(name="🎯 Skill Level", value=experience_level, inline=True)

    # Compulsory: Client Information
    verif_str = "💳 Pre-Funded" if payment_verified else "⚠️ Unverified"
    client_info = f"{client_name} ({client_country}) • {verif_str}"
    embed.add_field(name="👤 Client Info", value=client_info[:1024], inline=True)

    embed.add_field(name="📁 Type", value=project_type, inline=True)

    if query_label:
        embed.add_field(name="🏷️ Keyword", value=f"`{query_label}`", inline=True)
    if job.get("plan_category"):
        embed.add_field(name="🎯 Plan Category", value=f"`{job.get('plan_category')}`", inline=True)

    if skills:
        embed.add_field(name="🛠️ Category / Skills", value=skills[:1024], inline=False)

    footer_text = f"PeoplePerHour • {client_country}"
    if query_label:
        footer_text += f" • {query_label}"
    embed.set_footer(text=footer_text[:2048])
    embed.timestamp = posted_dt if posted_dt else discord.utils.utcnow()

    content = "🔄 **[UPDATED]** This PeoplePerHour job was updated!" if is_updated else ""
    return content, embed


def format_pph_thread_details(job: dict) -> str:
    """
    Builds a detailed Markdown message for the job's discussion thread with full, untruncated data.
    """
    title = job.get("title", "Untitled Job")
    job_url = job.get("url", "https://www.peopleperhour.com")
    description = job.get("description", "No detailed description provided.")
    budget = job.get("budget", "Not specified")
    project_type = job.get("project_type", "Fixed Price")
    skills = job.get("skills", "None listed")
    posted_time = job.get("posted_time", "")
    proposal_count = job.get("proposal_count") or job.get("proposals_count", "0")
    experience_level = job.get("experience_level", "Intermediate")
    duration = job.get("duration", "")
    client_name = job.get("client_name", "PPH Client")
    client_country = job.get("client_country", "International")
    client_location = job.get("client_location", client_country)
    client_member_since = job.get("client_member_since", "")
    client_id = job.get("client_id", "")
    payment_verified = job.get("payment_verified", False)
    category = job.get("category", "")
    sub_category = job.get("sub_category", "")

    posted_dt, exact_posted, rel_posted = parse_posted_time(posted_time)

    lines = [
        "__**Full Job Description**__",
        "",
        description,
        "",
        "__**Client Details**__",
        f"- **Buyer Name:** {client_name}",
        f"- **Location / Country:** {client_location}",
    ]

    if client_member_since:
        lines.append(f"- **Member Since:** {client_member_since}")
    if client_id:
        lines.append(f"- **Client ID:** {client_id}")
    lines.append(f"- **Payment Status:** {'💳 Pre-funded Project' if payment_verified else '⚠️ Unverified'}")

    lines.extend([
        "",
        "__**Job Details & Specifications**__",
        f"- **Budget:** {budget}",
        f"- **Project Type:** {project_type}",
        f"- **Proposals Received:** {proposal_count}",
        f"- **Skill / Experience Level:** {experience_level}",
        f"- **Posted Exact:** {exact_posted} ({rel_posted})",
    ])

    if duration:
        lines.append(f"- **Expected Duration:** {duration}")
    if category:
        cat_str = f"{category} > {sub_category}" if sub_category else category
        lines.append(f"- **Category:** {cat_str}")
    if skills and skills != "None listed":
        lines.append(f"- **Required Skills / Tags:** {skills}")

    lines.append("")
    lines.append(f"🔗 **[View & Send Proposal on PeoplePerHour]({job_url})**")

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
