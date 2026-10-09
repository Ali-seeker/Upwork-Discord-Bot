"""
kolabtree/formatter.py — Embed and thread formatter for Kolabtree projects.
"""

import discord

KOLABTREE_COLOR = 0x0D47A1  # Deep Royal Blue


def _clean_field_val(val: any, default: str = "N/A", max_len: int = 1024) -> str:
    s = str(val or "").strip()
    return (s if s else default)[:max_len]


def format_job_message(job: dict, is_updated: bool = False, query_label: str = "") -> tuple[str, discord.Embed]:
    """Formats the main Discord embed for a Kolabtree project."""
    title = _clean_field_val(job.get("title"), "Untitled Kolabtree Project", 240)
    if len(title) > 237:
        title = title[:237] + "..."

    url = job.get("url") or "https://www.kolabtree.com/projects"
    if not isinstance(url, str) or not url.startswith("http"):
        url = "https://www.kolabtree.com/projects"

    embed = discord.Embed(
        title=f"🔬 {title}",
        url=url,
        color=KOLABTREE_COLOR
    )

    budget = _clean_field_val(job.get("budget"), "Negotiable", 256)
    service_type = _clean_field_val(job.get("service_type"), "Scientific Consulting", 256)
    posted_date = _clean_field_val(job.get("posted_date"), "Recently", 256)
    timeline = _clean_field_val(job.get("timeline"), "", 100)

    embed.add_field(name="💰 Proposed Fee", value=f"**{budget}**", inline=True)
    if job.get("plan_category"):
        cat = _clean_field_val(job.get("plan_category"), "General", 256)
        embed.add_field(name="🎯 Plan Category", value=f"`{cat}`", inline=True)
    embed.add_field(name="🧬 Service / Type", value=service_type, inline=True)
    embed.add_field(name="📅 Posted", value=posted_date, inline=True)

    if timeline and timeline.lower() not in ("not specified", "flexible", "n/a"):
        embed.add_field(name="⏳ Hiring Timeline", value=timeline, inline=False)

    skills = job.get("skills", [])
    if isinstance(skills, list):
        cleaned_skills = [str(s).strip() for s in skills if str(s).strip()]
        if cleaned_skills:
            skills_str = ", ".join(cleaned_skills[:8])
            if len(skills_str) > 1000:
                skills_str = skills_str[:997] + "..."
            embed.add_field(name="🏷️ Subject Areas & Skills", value=skills_str, inline=False)

    desc = _clean_field_val(job.get("description"), "", 4000)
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
