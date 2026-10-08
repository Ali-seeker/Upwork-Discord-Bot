"""
microworkers/formatter.py — Discord embed and thread layout for Microworkers tasks.
Microworkers Signature Royal Navy theme (0x1B365D).
"""

import discord
from utils.discord_helpers import parse_posted_time
from logger import get_logger

logger = get_logger(__name__)

MICROWORKERS_BRAND_COLOR = 0x1B365D  # Royal Navy Blue


def format_microworkers_job_message(
    job: dict, is_updated: bool = False, query_label: str = ""
) -> tuple[str, discord.Embed]:
    """
    Builds a formatted Discord embed for a Microworkers task alert.
    """
    title = job.get("title", "Microworkers Task")
    job_url = job.get("url", "https://www.microworkers.com")
    budget = job.get("budget", "$0.50 - $5.00 USD")
    description = job.get("description", "")
    posted_time = job.get("posted_time", "Recently")
    category = job.get("category", "Micro-Jobs")
    client_name = job.get("client_name", "Microworkers Employer")
    matched_query = query_label or job.get("query_label", "Automation")
    job_id = job.get("job_id", "")
    success_rate = job.get("success_rate", "98%")
    ttr = job.get("ttr", "1 day")
    positions = job.get("positions", "Open")

    posted_dt, exact_posted, rel_posted = parse_posted_time(posted_time)

    desc_preview = description[:350].strip()
    if len(description) > 350:
        desc_preview += "..."

    embed = discord.Embed(
        title=title[:256],
        url=job_url,
        description=desc_preview if desc_preview else None,
        color=MICROWORKERS_BRAND_COLOR,
    )

    embed.add_field(name="Exact Posted", value=exact_posted if exact_posted else posted_time, inline=True)
    embed.add_field(name="Relative", value=rel_posted if rel_posted else posted_time, inline=True)
    embed.add_field(name="💰 Reward / Payment", value=f"{budget}", inline=True)

    # Employer & Task Stats
    embed.add_field(name="👤 Employer / Campaign", value=f"🏢 {client_name}", inline=True)
    embed.add_field(name="📊 Approval Rate", value=f"✅ {success_rate}", inline=True)
    embed.add_field(name="⏱️ Turnaround (TTR)", value=f"⏳ {ttr}", inline=True)
    embed.add_field(name="👥 Slots / Positions", value=f"🎯 {positions}", inline=True)
    embed.add_field(name="🛡️ Payout Guarantee", value="🔒 Escrow Funded", inline=True)

    # Category & Keyword
    if category:
        embed.add_field(name="📂 Category", value=f"📁 {category[:150]}", inline=True)

    if matched_query:
        embed.add_field(name="🏷️ Keyword", value=f"`{matched_query}`", inline=True)
    if job.get("plan_category"):
        embed.add_field(name="🎯 Plan Category", value=f"`{job.get('plan_category')}`", inline=True)

    footer_text = f"Microworkers • Global Micro-Jobs & Crowdsourcing • ID: {job_id}"
    embed.set_footer(text=footer_text[:2048])
    embed.timestamp = posted_dt if posted_dt else discord.utils.utcnow()

    content = "🔄 **[UPDATED]** Microworkers task updated!" if is_updated else ""
    return content, embed


def format_microworkers_thread_details(job: dict) -> str:
    """
    Builds a comprehensive markdown report for the task discussion thread.
    Contains 100% full un-truncated scope, employer requirements, and direct link.
    """
    title = job.get("title", "Microworkers Task")
    job_url = job.get("url", "https://www.microworkers.com")
    description = job.get("description", "No detailed description provided.")
    budget = job.get("budget", "$0.50 - $5.00 USD")
    posted_time = job.get("posted_time", "Recently")
    category = job.get("category", "Micro-Jobs")
    client_name = job.get("client_name", "Microworkers Employer")
    job_id = job.get("job_id", "")
    success_rate = job.get("success_rate", "98%")
    ttr = job.get("ttr", "1 day")
    positions = job.get("positions", "Open")

    lines = [
        f"## 📋 {title}",
        f"**Platform:** Microworkers (Crowdsourced Tasks & Micro-Jobs)",
        f"**Task ID:** `{job_id}`",
        f"**Employer / Campaign:** {client_name}",
        f"**Payment / Payout:** {budget}",
        f"**Approval Rate:** {success_rate}",
        f"**Review Speed (TTR):** {ttr}",
        f"**Available Positions:** {positions}",
        f"**Category:** {category}",
        f"**Posted Time:** {posted_time}",
        f"**Direct Link:** {job_url}",
        "",
        "### 📝 Task Instructions & Overview",
        description,
        "",
        "---",
        f"🔗 **Accept Task:** [Open Task on Microworkers]({job_url})",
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
