"""
workchest/formatter.py — Embed and thread formatter for WorkChest jobs.
"""

import discord

WORKCHEST_COLOR = 0x059669  # Emerald Green / WorkChest Brand


def format_job_message(job: dict, is_updated: bool = False, query_label: str = "") -> tuple[str, discord.Embed]:
    """Formats the main Discord embed for a WorkChest job."""
    title = job.get("title", "Untitled WorkChest Job")
    if len(title) > 240:
        title = title[:237] + "..."

    embed = discord.Embed(
        title=f"📦 {title}",
        url=job.get("url", "https://workchest.com/online-jobs"),
        color=WORKCHEST_COLOR
    )

    budget = job.get("budget", "Project / Fixed")
    client_name = job.get("client_name", "WorkChest Client")
    posted_date = job.get("posted_date", "Recently")
    bids = job.get("proposals_count", 0)
    skills = ", ".join(job.get("skills", ["Freelance"]))

    embed.add_field(name="💰 Budget", value=f"**{budget}**", inline=True)
    if job.get("plan_category"):
        embed.add_field(name="🎯 Plan Category", value=f"`{job.get('plan_category')}`", inline=True)
    embed.add_field(name="🏷️ Category", value=skills, inline=True)
    embed.add_field(name="📅 Posted", value=posted_date, inline=True)

    embed.add_field(name="📬 Proposals / Bids", value=str(bids), inline=True)
    embed.add_field(name="💳 Escrow Protection", value="✅ WorkChest Verified", inline=True)
    embed.add_field(name="👤 Client", value=client_name, inline=True)

    desc = job.get("description", "")
    if desc:
        preview = desc[:300] + "..." if len(desc) > 300 else desc
        embed.description = f"**Job Summary:**\n{preview}"

    footer_text = "WorkChest • Freelance Marketplace"
    if query_label:
        footer_text += f" • Keyword: {query_label}"
    embed.set_footer(text=footer_text)

    prefix = "🔄 **[UPDATED WORKCHEST JOB]**" if is_updated else "📦 **[NEW WORKCHEST JOB]**"
    content = f"{prefix} via **WorkChest**"

    return content, embed


def format_thread_details(job: dict) -> str:
    """Formats the initial message inside the auto-created discussion thread."""
    lines = [
        "## 📦 WorkChest Job Specifications",
        f"**Job Title:** {job.get('title', 'N/A')}",
        f"**Budget / Compensation:** {job.get('budget', 'Project / Fixed')}",
        f"**Category:** {', '.join(job.get('skills', ['Freelance']))}",
        f"**Posted Date:** {job.get('posted_date', 'Recently')}",
        f"**Total Bids / Proposals:** {job.get('proposals_count', 0)}",
        f"**Direct Apply Link:** {job.get('url', 'https://workchest.com/online-jobs')}",
        "",
        "### 📝 Full Scope & Requirements",
        job.get("description", "No extended description provided by client.")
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
