"""
solidgigs/formatter.py — Embed and thread formatter for SolidGigs jobs.
"""

import discord

SOLIDGIGS_COLOR = 0xFF5A5F  # Vibrant Coral Red / SolidGigs Brand


def format_job_message(job: dict, is_updated: bool = False, query_label: str = "") -> tuple[str, discord.Embed]:
    """Formats the main Discord embed for a SolidGigs job."""
    title = job.get("title", "Untitled SolidGigs Job")
    if len(title) > 240:
        title = title[:237] + "..."

    embed = discord.Embed(
        title=f"🎯 {title}",
        url=job.get("url", "https://solidgigs.com"),
        color=SOLIDGIGS_COLOR
    )

    budget = job.get("budget", "Competitive Hourly/Project")
    location = job.get("client_name", "Remote / Global")
    posted_date = job.get("posted_date", "Recently")
    skills = ", ".join(job.get("skills", ["Freelance"])[:4])

    embed.add_field(name="💰 Pay / Rate", value=f"**{budget}**", inline=True)
    embed.add_field(name="📍 Location", value=location, inline=True)
    if job.get("plan_category"):
        embed.add_field(name="🎯 Plan Category", value=f"`{job.get('plan_category')}`", inline=True)
    embed.add_field(name="📅 Added", value=posted_date, inline=True)

    embed.add_field(name="🏷️ Key Skills", value=skills if skills else "Freelance", inline=True)
    embed.add_field(name="⭐ Vetted Lead", value="✅ Hand-picked Top 1%", inline=True)
    embed.add_field(name="💼 Contract", value="Freelance / Remote", inline=True)

    desc = job.get("description", "")
    if desc:
        preview = desc[:300] + "..." if len(desc) > 300 else desc
        embed.description = f"**Opportunity Overview:**\n{preview}"

    footer_text = "SolidGigs • Curated Freelance Leads"
    if query_label:
        footer_text += f" • Category: {query_label}"
    embed.set_footer(text=footer_text)

    prefix = "🔄 **[UPDATED SOLIDGIGS LEAD]**" if is_updated else "🎯 **[NEW SOLIDGIGS LEAD]**"
    content = f"{prefix} via **SolidGigs**"

    return content, embed


def format_thread_details(job: dict) -> str:
    """Formats the initial message inside the auto-created discussion thread."""
    skills_list = ", ".join(job.get("skills", ["Freelance"]))
    lines = [
        "## 🎯 SolidGigs Lead Specifications",
        f"**Role Title:** {job.get('title', 'N/A')}",
        f"**Compensation:** {job.get('budget', 'Competitive Hourly/Project')}",
        f"**Location / Region:** {job.get('client_name', 'Remote / Global')}",
        f"**Skills & Badges:** {skills_list}",
        f"**Category Feed URL:** {job.get('url', 'https://solidgigs.com')}",
        "",
        "### 📝 Full Opportunity Brief",
        job.get("description", "No extended description provided.")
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
