"""
hourspent/formatter.py — Discord embed and thread layout for Hourspent freelance projects.
Hourspent Logo Blue branding theme (0x5A69CE) with Anti-Fraud Escrow protection details.
"""

import discord
from utils.discord_helpers import parse_posted_time

HOURSPENT_BRAND_COLOR = 0x5A69CE  # Hourspent Logo Blue (--hs-logo-blue rgb(90, 105, 206))


def format_hourspent_job_message(
    job: dict, is_updated: bool = False, query_label: str = ""
) -> tuple[str, discord.Embed]:
    """
    Builds a formatted Discord embed for an Hourspent project alert.
    """
    title = job.get("title", "Untitled Hourspent Project")
    job_url = job.get("url", "https://hourspent.com/marketplace")
    budget = job.get("budget", "Negotiable")
    skills = job.get("skills", "Freelance Services")
    description = job.get("description", "")
    posted_time = job.get("posted_time", "Recently")
    client_name = job.get("client_name", "Hourspent Client")
    client_location = job.get("client_location", "Remote")
    client_rating = job.get("client_rating", "Anti-Fraud Escrow Verified")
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
        color=HOURSPENT_BRAND_COLOR,
    )

    embed.add_field(name="Exact Posted", value=exact_posted, inline=True)
    embed.add_field(name="Relative", value=rel_posted, inline=True)
    embed.add_field(name="💰 Budget", value=f"{budget}", inline=True)

    # Proposals count
    embed.add_field(
        name="📬 Proposals",
        value=f"📥 {proposals_count} submitted (Direct Escrow)",
        inline=True,
    )

    # Skill Level
    embed.add_field(name="🎯 Skill Level", value=f"🟡 {experience_level}", inline=True)

    # Client Info (Hourspent Anti-Fraud Escrow)
    client_str = f"💳 Anti-Fraud Escrow • {client_name} ({client_location})"
    embed.add_field(name="👤 Client Info", value=client_str[:1024], inline=True)

    if matched_query:
        embed.add_field(name="🏷️ Keyword", value=f"`{matched_query}`", inline=True)
    if job.get("plan_category"):
        embed.add_field(name="🎯 Plan Category", value=f"`{job.get('plan_category')}`", inline=True)

    if skills:
        embed.add_field(name="🛠️ Skills / Category", value=skills[:1024], inline=False)

    job_id = job.get("job_id", "")
    footer_text = f"Hourspent • Global Freelance Marketplace • ID: {job_id}"
    embed.set_footer(text=footer_text[:2048])
    embed.timestamp = posted_dt if posted_dt else discord.utils.utcnow()

    content = "🔄 **[UPDATED]** Hourspent project updated!" if is_updated else ""
    return content, embed


def format_hourspent_thread_details(job: dict) -> str:
    """
    Builds a comprehensive markdown report for the project discussion thread.
    Contains 100% full un-truncated scope, client specifications, and submission guide.
    """
    title = job.get("title", "Untitled Hourspent Project")
    job_url = job.get("url", "https://hourspent.com/marketplace")
    description = job.get("description", "No description provided.")
    budget = job.get("budget", "Negotiable")
    posted_time = job.get("posted_time", "Recently")
    client_name = job.get("client_name", "Hourspent Client")
    client_location = job.get("client_location", "Remote")
    skills = job.get("skills", "")
    job_id = job.get("job_id", "")
    proposals_count = job.get("proposals_count", 0)

    lines = [
        f"## 📋 {title}",
        f"**Platform:** Hourspent Freelance Marketplace",
        f"**Project ID:** `{job_id}`",
        f"**Budget / Rate:** {budget}",
        f"**Applications:** {proposals_count} submitted",
        f"**Payment Protection:** Hourspent Anti-Fraud Escrow Guarantee",
        f"**Client Profile:** {client_name} ({client_location})",
        f"**Posted Date:** {posted_time}",
        f"**Direct Project URL:** {job_url}",
    ]

    if skills:
        lines.append(f"**Skills / Category:** {skills}")

    lines.extend([
        "",
        "---",
        "### 📝 Full Project Scope & Requirements",
        description,
        "",
        "---",
        "### 📌 How to Submit Proposal on Hourspent",
        f"1. Open the project page: [View on Hourspent]({job_url})",
        "2. Submit your tailored proposal directly through Hourspent's Workstream escrow client.",
        "3. All payments and milestone disbursements are safely held in anti-fraud escrow.",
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
