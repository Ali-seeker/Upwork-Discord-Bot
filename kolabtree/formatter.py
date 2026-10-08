"""
kolabtree/formatter.py — Embed and thread formatter for Kolabtree projects.
"""

import discord

KOLABTREE_COLOR = 0x0D47A1  # Deep Royal Blue


def format_job_message(job: dict, is_updated: bool = False, query_label: str = "") -> tuple[str, discord.Embed]:
    """Formats the main Discord embed for a Kolabtree project."""
    title = job.get("title", "Untitled Kolabtree Project")
    if len(title) > 240:
        title = title[:237] + "..."

    embed = discord.Embed(
        title=f"🔬 {title}",
        url=job.get("url", "https://www.kolabtree.com/projects"),
        color=KOLABTREE_COLOR
    )

    budget = job.get("budget", "Negotiable")
    service_type = job.get("service_type", "Scientific Consulting")
    posted_date = job.get("posted_date", "Recently")
    timeline = job.get("timeline", "Not specified")

    embed.add_field(name="💰 Proposed Fee", value=f"**{budget}**", inline=True)
    if job.get("plan_category"):
        embed.add_field(name="🎯 Plan Category", value=f"`{job.get('plan_category')}`", inline=True)
    embed.add_field(name="🧬 Service / Type", value=service_type, inline=True)
    embed.add_field(name="📅 Posted", value=posted_date, inline=True)

    if timeline and timeline != "Not specified":
        embed.add_field(name="⏳ Hiring Timeline", value=timeline[:100], inline=False)

    skills = job.get("skills", [])
    if skills:
        skills_str = ", ".join(skills[:8])
        if len(skills_str) > 1000:
            skills_str = skills_str[:997] + "..."
        embed.add_field(name="🏷️ Subject Areas & Skills", value=skills_str, inline=False)

    desc = job.get("description", "")
    if desc:
        preview = desc[:300] + "..." if len(desc) > 300 else desc
        embed.description = f"**Project Overview:**\n{preview}"

    if query_label:
        embed.set_footer(text=f"Kolabtree • Keyword: {query_label} • 100% Escrow Funded")
    else:
        embed.set_footer(text="Kolabtree • Scientific & Data Science Marketplace • 100% Escrow Funded")

    prefix = "🔄 **[UPDATED PROJECT]**" if is_updated else "🔬 **[NEW SCIENTIFIC PROJECT]**"
    content = f"{prefix} via **Kolabtree**"

    return content, embed


def format_thread_details(job: dict) -> str:
    """Formats the detailed initial message inside the auto-created discussion thread."""
    lines = [
        "## 🔬 Kolabtree Project Specifications",
        f"**Project Title:** {job.get('title', 'N/A')}",
        f"**Proposed Fee / Budget:** {job.get('budget', 'Negotiable')}",
        f"**Service Type:** {job.get('service_type', 'Consulting')}",
        f"**Posted Date:** {job.get('posted_date', 'Recently')}",
        f"**Hiring Timeline:** {job.get('timeline', 'Flexible')}",
        f"**Direct Bid / Project Link:** {job.get('url', 'https://www.kolabtree.com/projects')}",
        "",
        "### 📚 Subject Areas & Domain Specialization",
    ]

    skills = job.get("skills", [])
    if skills:
        for s in skills:
            lines.append(f"- {s}")
    else:
        lines.append("- Interdisciplinary Scientific / Technical Consulting")

    lines.extend([
        "",
        "### 📝 Full Project Scope & Context",
        job.get("description", "No additional description provided."),
        "",
        "---",
        "💡 *Submit quotes, bid on statement of work, or collaborate directly with the client on Kolabtree.*"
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
