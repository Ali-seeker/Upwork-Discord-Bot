"""
designs99/formatter.py — Embed and thread formatter for 99designs contests.
"""

import discord

DESIGNS99_COLOR = 0xFA5D43  # Coral Red


def format_job_message(job: dict, is_updated: bool = False, query_label: str = "") -> tuple[str, discord.Embed]:
    """Formats the main Discord embed for a 99designs contest."""
    title = job.get("title", "Untitled 99designs Contest")
    if len(title) > 240:
        title = title[:237] + "..."

    embed = discord.Embed(
        title=f"🎨 {title}",
        url=job.get("url", "https://99designs.com/contests"),
        color=DESIGNS99_COLOR
    )

    budget = job.get("budget", "Negotiable")
    category = job.get("category", "Design Contest")
    proposals = job.get("proposals_count", 0)
    guaranteed = "✅ Guaranteed Prize" if job.get("payment_verified") else "Pre-funded Escrow"

    embed.add_field(name="💰 Prize / Package", value=f"**{budget}**", inline=True)
    if job.get("plan_category"):
        embed.add_field(name="🎯 Plan Category", value=f"`{job.get('plan_category')}`", inline=True)
    embed.add_field(name="🏷️ Category", value=category, inline=True)
    embed.add_field(name="📬 Entries / Designs", value=str(proposals), inline=True)
    embed.add_field(name="💳 Payment Guarantee", value=guaranteed, inline=True)

    desc = job.get("description", "")
    if desc:
        preview = desc[:300] + "..." if len(desc) > 300 else desc
        embed.description = f"**Brief Summary:**\n{preview}"

    footer_text = "99designs • Global Creative Marketplace"
    if query_label:
        footer_text += f" • Keyword: {query_label}"
    embed.set_footer(text=footer_text)

    prefix = "🔄 **[UPDATED CONTEST]**" if is_updated else "🎨 **[NEW DESIGN CONTEST]**"
    content = f"{prefix} via **99designs**"

    return content, embed


def format_thread_details(job: dict) -> str:
    """Formats the initial message inside the auto-created discussion thread."""
    lines = [
        "## 🎨 99designs Contest Specifications",
        f"**Contest Title:** {job.get('title', 'N/A')}",
        f"**Prize / Package:** {job.get('budget', 'Negotiable')}",
        f"**Design Category:** {job.get('category', 'Creative Design')}",
        f"**Submissions Count:** {job.get('proposals_count', 0)}",
        f"**Direct Contest URL:** {job.get('url', 'https://99designs.com/contests')}",
        "",
        "### 📝 Full Client Brief & Scope",
        job.get("description", "No additional description provided."),
        "",
        "---",
        "💡 *Submit entries, review project guidelines, or submit design concepts directly on 99designs.*"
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
