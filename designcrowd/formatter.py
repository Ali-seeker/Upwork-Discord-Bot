"""
designcrowd/formatter.py — Embed and thread formatter for DesignCrowd jobs.
"""

import discord

DESIGNCROWD_COLOR = 0x2A62FF  # Cobalt Blue


def format_job_message(job: dict, is_updated: bool = False, query_label: str = "") -> tuple[str, discord.Embed]:
    """Formats the main Discord embed for a DesignCrowd job."""
    title = job.get("title", "Untitled DesignCrowd Job")
    if len(title) > 240:
        title = title[:237] + "..."

    embed = discord.Embed(
        title=f"🎨 {title}",
        url=job.get("url", "https://www.designcrowd.com/jobs"),
        color=DESIGNCROWD_COLOR
    )

    budget = job.get("budget", "Negotiable")
    category = job.get("category", "Design Job")
    time_left = job.get("time_left", "Active")
    proposals = job.get("proposals_count", 0)
    guaranteed = "✅ Guaranteed" if job.get("payment_verified") else "Escrow Available"

    embed.add_field(name="💰 Budget / Prize", value=f"**{budget}**", inline=True)
    if job.get("plan_category"):
        embed.add_field(name="🎯 Plan Category", value=f"`{job.get('plan_category')}`", inline=True)
    embed.add_field(name="🏷️ Category", value=category, inline=True)
    embed.add_field(name="⏳ Timeline", value=time_left, inline=True)

    embed.add_field(name="📬 Designs / Bids", value=str(proposals), inline=True)
    embed.add_field(name="💳 Payment Status", value=guaranteed, inline=True)

    desc = job.get("description", "")
    if desc:
        preview = desc[:300] + "..." if len(desc) > 300 else desc
        embed.description = f"**Project Scope:**\n{preview}"

    footer_text = "DesignCrowd • Creative Freelance Network"
    if query_label:
        footer_text += f" • Keyword: {query_label}"
    embed.set_footer(text=footer_text)

    prefix = "🔄 **[UPDATED DESIGN JOB]**" if is_updated else "🎨 **[NEW DESIGN JOB]**"
    content = f"{prefix} via **DesignCrowd**"

    return content, embed


def format_thread_details(job: dict) -> str:
    """Formats the initial message inside the auto-created discussion thread."""
    lines = [
        "## 🎨 DesignCrowd Project Specifications",
        f"**Project Title:** {job.get('title', 'N/A')}",
        f"**Budget / Prize:** {job.get('budget', 'Negotiable')}",
        f"**Design Category:** {job.get('category', 'Creative Design')}",
        f"**Time Remaining:** {job.get('time_left', 'Active')}",
        f"**Submissions Count:** {job.get('proposals_count', 0)}",
        f"**Direct Project Link:** {job.get('url', 'https://www.designcrowd.com/jobs')}",
        "",
        "### 📝 Full Project Scope & Instructions",
        job.get("description", "No additional description provided."),
        "",
        "---",
        "💡 *Submit creative entries, view design briefs, or participate directly on DesignCrowd.*"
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
