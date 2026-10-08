"""
seoclerks/formatter.py — Discord embed and thread layout for SEOClerks buyer requests.
SEOClerks Signature Emerald Green theme (0x28A745).
"""

import discord
from utils.discord_helpers import parse_posted_time
from logger import get_logger

logger = get_logger(__name__)

SEOCLERKS_BRAND_COLOR = 0x28A745  # Emerald Green


def format_seoclerks_job_message(
    job: dict, is_updated: bool = False, query_label: str = ""
) -> tuple[str, discord.Embed]:
    """
    Builds a formatted Discord embed for a SEOClerks buyer request alert.
    """
    title = job.get("title", "SEOClerks Buyer Request")
    job_url = job.get("url", "https://www.seoclerks.com/want")
    budget = job.get("budget", "Negotiable")
    description = job.get("description", "")
    posted_time = job.get("posted_time", "Recently")
    category = job.get("category", "General Freelance")
    client_name = job.get("client_name", "SEOClerks Buyer")
    matched_query = query_label or job.get("query_label", "Automation")
    job_id = job.get("job_id", "")
    experience_level = job.get("experience_level", "Intermediate")

    posted_dt, exact_posted, rel_posted = parse_posted_time(posted_time)

    desc_preview = description[:350].strip()
    if len(description) > 350:
        desc_preview += "..."

    embed = discord.Embed(
        title=title[:256],
        url=job_url,
        description=desc_preview if desc_preview else None,
        color=SEOCLERKS_BRAND_COLOR,
    )

    embed.add_field(name="Exact Posted", value=exact_posted if exact_posted else posted_time, inline=True)
    embed.add_field(name="Relative", value=rel_posted if rel_posted else posted_time, inline=True)
    embed.add_field(name="💰 Budget / Max Offer", value=f"{budget}", inline=True)

    # Client & Verification
    embed.add_field(name="👤 Client / Buyer", value=f"💼 {client_name}", inline=True)
    embed.add_field(name="🎯 Skill Level", value=f"🟢 {experience_level}", inline=True)
    embed.add_field(name="🛡️ Escrow Protection", value="🔒 Ionicware Escrow", inline=True)

    # Category & Keyword
    if category:
        embed.add_field(name="📂 Category", value=f"📁 {category[:150]}", inline=True)

    if matched_query:
        embed.add_field(name="🏷️ Keyword", value=f"`{matched_query}`", inline=True)
    if job.get("plan_category"):
        embed.add_field(name="🎯 Plan Category", value=f"`{job.get('plan_category')}`", inline=True)

    footer_text = f"SEOClerks • Marketplace for Freelancers • ID: {job_id}"
    embed.set_footer(text=footer_text[:2048])
    embed.timestamp = posted_dt if posted_dt else discord.utils.utcnow()

    content = "🔄 **[UPDATED]** SEOClerks Buyer Request updated!" if is_updated else ""
    return content, embed


def format_seoclerks_thread_details(job: dict) -> str:
    """
    Builds a comprehensive markdown report for the project discussion thread.
    Contains 100% full un-truncated scope, client details, and direct bid link.
    """
    title = job.get("title", "SEOClerks Buyer Request")
    job_url = job.get("url", "https://www.seoclerks.com/want")
    description = job.get("description", "No detailed description provided.")
    budget = job.get("budget", "Negotiable")
    posted_time = job.get("posted_time", "Recently")
    category = job.get("category", "General Freelance")
    client_name = job.get("client_name", "SEOClerks Buyer")
    job_id = job.get("job_id", "")

    lines = [
        f"## 📋 {title}",
        f"**Platform:** SEOClerks (Marketplace for Freelancers & Digital Services)",
        f"**Job ID:** `{job_id}`",
        f"**Client / Buyer:** {client_name}",
        f"**Budget / Max Offer:** {budget}",
        f"**Category:** {category}",
        f"**Posted Time:** {posted_time}",
        f"**Payment Protection:** 🛡️ Ionicware Escrow Secured",
        f"**Direct Link:** {job_url}",
        "",
        "### 📝 Detailed Project Scope & Instructions",
        description,
        "",
        "---",
        f"🔗 **Submit Bid / Proposal:** [Open Request on SEOClerks]({job_url})",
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
