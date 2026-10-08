"""
cadcrowd/formatter.py — Embed and thread formatter for Cad Crowd jobs.
"""

import discord

CADCROWD_COLOR = 0xFF6600  # Electric Orange


def format_job_message(job: dict, is_updated: bool = False, query_label: str = "") -> tuple[str, discord.Embed]:
    """Formats the main Discord embed for a Cad Crowd job."""
    title = job.get("title", "Untitled Cad Crowd Job")
    if len(title) > 240:
        title = title[:237] + "..."

    embed = discord.Embed(
        title=f"📐 {title}",
        url=job.get("url", "https://www.cadcrowd.com/jobs/search"),
        color=CADCROWD_COLOR
    )

    budget = job.get("budget", "Negotiable")
    work_type = job.get("work_type", "Remote")
    experience_level = job.get("experience_level", "Intermediate")
    duration = job.get("duration", "Flexible")
    posted_date = job.get("posted_date", "Recently")
    proposals = job.get("proposals_count", 0)
    country = job.get("client_country", "International")

    embed.add_field(name="💰 Budget / Rate", value=f"**{budget}**", inline=True)
    embed.add_field(name="🎯 Experience", value=experience_level, inline=True)
    embed.add_field(name="💼 Model / Type", value=work_type, inline=True)

    embed.add_field(name="⏳ Duration", value=duration, inline=True)
    embed.add_field(name="📬 Applicants", value=str(proposals), inline=True)
    embed.add_field(name="🌐 Client Location", value=country, inline=True)
    if job.get("plan_category"):
        embed.add_field(name="🎯 Plan Category", value=f"`{job.get('plan_category')}`", inline=True)

    skills = job.get("skills", [])
    if skills:
        skills_str = ", ".join(skills[:8])
        if len(skills_str) > 1000:
            skills_str = skills_str[:997] + "..."
        embed.add_field(name="🛠️ CAD Skills & Services", value=skills_str, inline=False)

    desc = job.get("description", "")
    if desc:
        preview = desc[:300] + "..." if len(desc) > 300 else desc
        embed.description = f"**Job Brief:**\n{preview}"

    footer_text = f"Cad Crowd • Posted: {posted_date}"
    if query_label:
        footer_text += f" • Keyword: {query_label}"
    embed.set_footer(text=footer_text)

    prefix = "🔄 **[UPDATED JOB]**" if is_updated else "📐 **[NEW CAD JOB]**"
    content = f"{prefix} via **Cad Crowd**"

    return content, embed


def format_thread_details(job: dict) -> str:
    """Formats the initial message inside the auto-created discussion thread."""
    lines = [
        "## 📐 Cad Crowd Project Specifications",
        f"**Job Title:** {job.get('title', 'N/A')}",
        f"**Budget / Rate:** {job.get('budget', 'Negotiable')}",
        f"**Work Model:** {job.get('work_type', 'Remote')}",
        f"**Experience Required:** {job.get('experience_level', 'Intermediate')}",
        f"**Estimated Duration:** {job.get('duration', 'Flexible')}",
        f"**Posted Date:** {job.get('posted_date', 'Recently')}",
        f"**Applicants / Quotes:** {job.get('proposals_count', 0)}",
        f"**Client Country / Location:** {job.get('client_country', 'International')}",
    ]

    spend = job.get("client_spend")
    if spend:
        lines.append(f"**Client History:** {spend}")

    lines.extend([
        f"**Direct Bid / Apply URL:** {job.get('url', 'https://www.cadcrowd.com/jobs/search')}",
        "",
        "### 🛠️ Required CAD Disciplines & Skills",
    ])

    skills = job.get("skills", [])
    if skills:
        for s in skills:
            lines.append(f"- {s}")
    else:
        lines.append("- CAD Design / Drafting Services")

    lines.extend([
        "",
        "### 📝 Full Project Scope & Instructions",
        job.get("description", "No additional description provided."),
        "",
        "---",
        "💡 *Submit a quote, upload portfolio work, or contact the hiring company directly on Cad Crowd.*"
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
