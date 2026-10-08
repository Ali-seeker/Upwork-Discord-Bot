"""
legiit/formatter.py — Embed and thread formatter for Legiit jobs.
"""

import discord

LEGIIT_COLOR = 0x10B981  # Emerald Green


def format_job_message(job: dict, is_updated: bool = False, query_label: str = "") -> tuple[str, discord.Embed]:
    """Formats the main Discord embed for a Legiit job."""
    title = job.get("title", "Untitled Legiit Job")
    if len(title) > 240:
        title = title[:237] + "..."

    embed = discord.Embed(
        title=f"💼 {title}",
        url=job.get("url", "https://legiit.com/job"),
        color=LEGIIT_COLOR
    )

    budget = job.get("budget", "Negotiable")
    client_name = job.get("client_name", "Legiit Buyer")
    posted_date = job.get("posted_date", "Recently")
    bids = job.get("proposals_count", 0)

    embed.add_field(name="💰 Budget", value=f"**{budget}**", inline=True)
    if job.get("plan_category"):
        embed.add_field(name="🎯 Plan Category", value=f"`{job.get('plan_category')}`", inline=True)
    embed.add_field(name="👤 Client", value=client_name, inline=True)
    embed.add_field(name="📅 Posted", value=posted_date, inline=True)

    embed.add_field(name="📬 Proposals / Bids", value=str(bids), inline=True)
    embed.add_field(name="💳 Escrow Protection", value="✅ Verified Deposit", inline=True)

    desc = job.get("description", "")
    if desc:
        preview = desc[:300] + "..." if len(desc) > 300 else desc
        embed.description = f"**Buyer Brief:**\n{preview}"

    footer_text = "Legiit • Digital Freelance Marketplace"
    if query_label:
        footer_text += f" • Keyword: {query_label}"
    embed.set_footer(text=footer_text)

    prefix = "🔄 **[UPDATED LEGIIT JOB]**" if is_updated else "💼 **[NEW LEGIIT JOB]**"
    content = f"{prefix} via **Legiit**"

    return content, embed


def format_thread_details(job: dict) -> str:
    """Formats the initial message inside the auto-created discussion thread."""
    lines = [
        "## 💼 Legiit Job Specifications",
        f"**Job Title:** {job.get('title', 'N/A')}",
        f"**Budget:** {job.get('budget', 'Negotiable')}",
        f"**Buyer / Client:** {job.get('client_name', 'Legiit Buyer')}",
        f"**Posted Date:** {job.get('posted_date', 'Recently')}",
        f"**Total Bids:** {job.get('proposals_count', 0)}",
        f"**Direct Bid / Proposal Link:** {job.get('url', 'https://legiit.com/job')}",
        "",
        "### 📝 Full Buyer Request Scope",
        job.get("description", "No additional description provided."),
        "",
        "---",
        "💡 *Submit a proposal or message the buyer directly on Legiit.*"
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
