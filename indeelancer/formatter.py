"""
indeelancer/formatter.py — Discord embed and thread layout for Indeelancer project briefs.
Indeelancer Indigo/Blurple branding theme (0x635BFF) with Stripe-funded milestone details.
"""

import discord
from utils.discord_helpers import parse_posted_time

INDEELANCER_BRAND_COLOR = 0x635BFF  # Indeelancer Stripe Indigo / Blurple rgb(99, 91, 255)


def format_indeelancer_job_message(
    job: dict, is_updated: bool = False, query_label: str = ""
) -> tuple[str, discord.Embed]:
    """
    Builds a formatted Discord embed for an Indeelancer brief alert.
    """
    title = job.get("title", "Untitled Indeelancer Brief")
    job_url = job.get("url", "https://www.indeelancer.com/find-work")
    budget = job.get("budget", "Budget not specified")
    skills = job.get("skills", "Software & IT")
    description = job.get("description", "")
    posted_time = job.get("posted_time", "Recently")
    client_name = job.get("client_name", "Verified Buyer")
    client_location = job.get("client_location", "UTC")
    client_rating = job.get("client_rating", "Verified Buyer")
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
        color=INDEELANCER_BRAND_COLOR,
    )

    embed.add_field(name="Exact Posted", value=exact_posted, inline=True)
    embed.add_field(name="Relative", value=rel_posted, inline=True)
    embed.add_field(name="💰 Budget", value=f"{budget} (USD)", inline=True)

    # Proposals count
    embed.add_field(
        name="📬 Proposals",
        value=f"📥 {proposals_count} Proposal{'s' if proposals_count != 1 else ''}",
        inline=True,
    )

    # Skill Level
    embed.add_field(name="🎯 Skill Level", value=f"🟡 {experience_level}", inline=True)

    # Client Info (Indeelancer Milestone Escrow via Stripe)
    client_str = f"💳 Stripe Funded • {client_name} ({client_location}) • {client_rating}"
    embed.add_field(name="👤 Buyer Info", value=client_str[:1024], inline=True)

    if matched_query:
        embed.add_field(name="🏷️ Keyword", value=f"`{matched_query}`", inline=True)
    if job.get("plan_category"):
        embed.add_field(name="🎯 Plan Category", value=f"`{job.get('plan_category')}`", inline=True)

    if skills:
        embed.add_field(name="🛠️ Required Skills & Priorities", value=skills[:1024], inline=False)

    job_id = job.get("job_id", "")
    footer_text = f"Indeelancer • Curated Software & IT Briefs • {job_id}"
    embed.set_footer(text=footer_text[:2048])
    embed.timestamp = posted_dt if posted_dt else discord.utils.utcnow()

    content = "🔄 **[UPDATED]** Indeelancer project brief updated!" if is_updated else ""
    return content, embed


def format_indeelancer_thread_details(job: dict) -> str:
    """
    Builds a comprehensive markdown report for the brief discussion thread.
    Contains 100% full un-truncated scope, buyer specifications, and submission guide.
    """
    title = job.get("title", "Untitled Indeelancer Brief")
    job_url = job.get("url", "https://www.indeelancer.com/find-work")
    description = job.get("description", "No description provided.")
    budget = job.get("budget", "Budget not specified")
    posted_time = job.get("posted_time", "Recently")
    client_name = job.get("client_name", "Verified Buyer")
    client_location = job.get("client_location", "UTC")
    client_rating = job.get("client_rating", "Verified Buyer")
    skills = job.get("skills", "")
    job_id = job.get("job_id", "")
    proposals_count = job.get("proposals_count", 0)

    lines = [
        f"## 📋 {title}",
        f"**Platform:** Indeelancer Curated Briefs Marketplace",
        f"**Brief ID:** `{job_id}`",
        f"**Budget (USD):** {budget}",
        f"**Proposals Submitted:** {proposals_count} proposals",
        f"**Payment Protection:** Upfront Stripe Milestone Escrow",
        f"**Buyer Profile:** {client_name} ({client_location}) • {client_rating}",
        f"**Posted Date:** {posted_time}",
        f"**Brief URL:** {job_url}",
    ]

    if skills:
        lines.append(f"**Required Skills:** {skills}")

    lines.extend([
        "",
        "---",
        "### 📝 Full Brief Description & Scope",
        description,
        "",
        "---",
        "### 📌 How to Submit Proposal on Indeelancer",
        f"1. Open the project brief: [View on Indeelancer]({job_url})",
        "2. Submit your curated proposal directly to the buyer with milestone breakdowns.",
        "3. All payments are securely protected and disbursed via Stripe milestone approvals.",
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
