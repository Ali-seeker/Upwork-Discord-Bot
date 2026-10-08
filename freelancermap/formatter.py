"""
freelancermap/formatter.py — Discord embed and thread layout for Freelancermap IT projects.
Freelancermap Signature Mint Teal branding theme (0x00FFC8).
"""

import discord
from utils.discord_helpers import parse_posted_time

FREELANCERMAP_BRAND_COLOR = 0x00FFC8  # Freelancermap Signature Mint Teal


def format_freelancermap_job_message(
    job: dict, is_updated: bool = False, query_label: str = ""
) -> tuple[str, discord.Embed]:
    """
    Builds a formatted Discord embed for a Freelancermap project alert.
    """
    title = job.get("title", "Untitled Freelancermap Project")
    job_url = job.get("url", "https://www.freelancermap.com/projects")
    budget = job.get("budget", "Negotiable / Contract")
    skills_list = job.get("skills", [])
    skills = ", ".join(skills_list) if isinstance(skills_list, list) and skills_list else ""
    description = job.get("description", "")
    posted_time = job.get("posted_time", "Recently")
    company = job.get("company", "Direct Client")
    location = job.get("location", "European Union / Global")
    remote = job.get("remote", "Remote / On-site")
    proposals_count = job.get("proposals_count", 0)
    experience_level = job.get("experience_level", "Intermediate")
    matched_query = query_label or job.get("query_label", "Automation")

    posted_dt, exact_posted, rel_posted = parse_posted_time(posted_time)

    desc_preview = description[:350].strip()
    if len(description) > 350:
        desc_preview += "..."

    embed = discord.Embed(
        title=title[:256],
        url=job_url,
        description=desc_preview if desc_preview else None,
        color=FREELANCERMAP_BRAND_COLOR,
    )

    embed.add_field(name="Exact Posted", value=exact_posted, inline=True)
    embed.add_field(name="Relative", value=rel_posted, inline=True)
    embed.add_field(name="💰 Budget / Rate", value=f"{budget}", inline=True)

    # Proposals count
    embed.add_field(
        name="📬 Applications",
        value=f"📥 {proposals_count} submitted",
        inline=True,
    )

    # Skill Level
    embed.add_field(name="🎯 Skill Level", value=f"🟡 {experience_level}", inline=True)

    # Client Info & Location
    client_str = f"🏢 {company} • 📍 {location}"
    embed.add_field(name="👤 Client / Org", value=client_str[:1024], inline=True)

    # Work Model
    embed.add_field(name="💻 Work Model", value=f"🌐 {remote}", inline=True)

    if matched_query:
        embed.add_field(name="🏷️ Keyword", value=f"`{matched_query}`", inline=True)
    if job.get("plan_category"):
        embed.add_field(name="🎯 Plan Category", value=f"`{job.get('plan_category')}`", inline=True)

    if skills:
        embed.add_field(name="🛠️ Skills / Category", value=skills[:1024], inline=False)

    job_id = job.get("job_id", "")
    footer_text = f"Freelancermap • IT Freelance & Contracting Network • ID: {job_id}"
    embed.set_footer(text=footer_text[:2048])
    embed.timestamp = posted_dt if posted_dt else discord.utils.utcnow()

    content = "🔄 **[UPDATED]** Freelancermap project updated!" if is_updated else ""
    return content, embed


def format_freelancermap_thread_details(job: dict) -> str:
    """
    Builds a comprehensive markdown report for the project discussion thread.
    Contains 100% full un-truncated scope, client specifications, and direct link.
    """
    title = job.get("title", "Untitled Freelancermap Project")
    job_url = job.get("url", "https://www.freelancermap.com/projects")
    description = job.get("description", "No description provided.")
    budget = job.get("budget", "Negotiable / Contract")
    posted_time = job.get("posted_time", "Recently")
    company = job.get("company", "Direct Client")
    location = job.get("location", "European Union / Global")
    remote = job.get("remote", "Remote / On-site")
    skills_list = job.get("skills", [])
    skills = ", ".join(skills_list) if isinstance(skills_list, list) and skills_list else "IT & Software Development"
    job_id = job.get("job_id", "")
    proposals_count = job.get("proposals_count", 0)

    lines = [
        f"## 📋 {title}",
        f"**Platform:** Freelancermap (IT Freelance & Contracting Marketplace)",
        f"**Project ID:** `{job_id}`",
        f"**Rate / Budget:** {budget}",
        f"**Work Model:** {remote}",
        f"**Location:** {location}",
        f"**Hiring Organization / Client:** {company}",
        f"**Applications:** {proposals_count} submitted",
        f"**Direct Link:** {job_url}",
        "",
        "### 🛠️ Key Skills & Requirements",
        f"{skills}",
        "",
        "### 📝 Full Project Scope & Description",
        f"{description}",
        "",
        "---",
        f"🔗 **Apply directly on Freelancermap:** {job_url}",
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
