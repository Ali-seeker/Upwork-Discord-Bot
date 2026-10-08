"""
freelancexchain/formatter.py — Discord embed and thread layout for FreelanceXchain projects.
"""

from datetime import datetime, timezone
import discord
from utils.discord_helpers import parse_posted_time

FREELANCEXCHAIN_BRAND_COLOR = 0x00E5FF  # Web3 Cyan / Ethereum Escrow Glow


def format_freelancexchain_job_message(
    job: dict, is_updated: bool = False, query_label: str = ""
) -> tuple[str, discord.Embed]:
    """
    Builds a formatted Discord embed for a FreelanceXchain project alert.
    """
    title = job.get("title", "Untitled FreelanceXchain Project")
    job_url = job.get("url", "https://www.freelancexchain.works/projects")
    budget = job.get("budget", "Not specified")
    skills = job.get("skills", "Web3, Blockchain")
    description = job.get("description", "")
    posted_time = job.get("posted_time", "Recently")
    client_name = job.get("client_name", "Verified Employer")
    client_location = job.get("client_location", "Global (Web3 Smart Escrow)")
    category = job.get("category", "")
    deadline = job.get("deadline", "")
    payment_verified = job.get("payment_verified", True)
    freelancer_limit = job.get("freelancer_limit", 1)
    proposals_count = job.get("proposals_count", 0)
    experience_level = job.get("experience_level", "Intermediate")
    matched_query = query_label or job.get("query_label", "Automation")
    is_rush = job.get("is_rush", False)

    posted_dt, exact_posted, rel_posted = parse_posted_time(posted_time)

    desc_preview = description[:350].strip()
    if len(description) > 350:
        desc_preview += "..."

    embed = discord.Embed(
        title=title[:256],
        url=job_url,
        description=desc_preview if desc_preview else None,
        color=FREELANCEXCHAIN_BRAND_COLOR,
    )

    embed.add_field(name="Exact Posted", value=exact_posted, inline=True)
    embed.add_field(name="Relative", value=rel_posted, inline=True)
    embed.add_field(name="💰 Budget", value=f"{budget} (Smart Escrow)", inline=True)

    # Proposals / Capacity
    embed.add_field(
        name="📬 Bids / Limit",
        value=f"📥 {proposals_count} Bids (Max {freelancer_limit} Freelancer)",
        inline=True,
    )

    # Skill Level
    embed.add_field(name="🎯 Skill Level", value=f"🟡 {experience_level}", inline=True)

    # Client / Escrow Info
    client_str = f"💳 Smart Escrow Verified • {client_name}"
    embed.add_field(name="👤 Client & Escrow", value=client_str[:1024], inline=True)

    if deadline and deadline != "Flexible":
        deadline_dt, exact_dl, _ = parse_posted_time(deadline)
        embed.add_field(name="⏱️ Deadline", value=exact_dl if exact_dl else deadline[:50], inline=True)

    if is_rush:
        embed.add_field(name="⚡ Priority", value="🔥 **Rush Milestone** (+25%)", inline=True)

    if matched_query:
        embed.add_field(name="🏷️ Keyword", value=f"`{matched_query}`", inline=True)
    if job.get("plan_category"):
        embed.add_field(name="🎯 Plan Category", value=f"`{job.get('plan_category')}`", inline=True)

    if category:
        embed.add_field(name="📂 Category", value=f"📁 {category}", inline=True)

    if skills:
        embed.add_field(name="🛠️ Skills / Tags", value=skills[:1024], inline=False)

    job_id = job.get("job_id", "")
    footer_text = f"FreelanceXchain • Smart Contract Escrow Secured • {job_id}"
    embed.set_footer(text=footer_text[:2048])
    embed.timestamp = posted_dt if posted_dt else discord.utils.utcnow()

    content = "🔄 **[UPDATED]** FreelanceXchain project updated!" if is_updated else ""
    return content, embed


def format_freelancexchain_thread_details(job: dict) -> str:
    """
    Builds a comprehensive markdown report for the project discussion thread.
    Contains 100% full un-truncated brief, milestone breakdown, and smart contract specs.
    """
    title = job.get("title", "Untitled FreelanceXchain Project")
    job_url = job.get("url", "https://www.freelancexchain.works/projects")
    description = job.get("description", "No description provided.")
    budget = job.get("budget", "Not specified")
    skills = job.get("skills", "None specified")
    category = job.get("category", "General")
    deadline = job.get("deadline", "Not specified")
    posted_time = job.get("posted_time", "Recently")
    client_name = job.get("client_name", "Verified Employer")
    client_location = job.get("client_location", "Global (Web3 Smart Escrow)")
    status = job.get("status", "Open")
    job_id = job.get("job_id", "")
    freelancer_limit = job.get("freelancer_limit", 1)
    milestones = job.get("milestones", [])

    posted_dt, exact_posted, rel_posted = parse_posted_time(posted_time)

    lines = [
        f"## ⛓️ {title}",
        f"**Project ID:** `{job_id}` | **Status:** `{status}` | **Escrow:** `Audited Smart Contract`",
        f"**Direct Link:** {job_url}",
        "",
        "### 📝 Full Project Description",
        description,
        "",
        "---",
        "### 💎 Smart Contract & Budget Specifications",
        f"- **Total Escrow Budget:** {budget} (USDC / Crypto Escrow)",
        f"- **Payment Security:** ✅ Verified Smart Contract Escrow (Funds Locked Upfront)",
        f"- **Freelancer Capacity:** {freelancer_limit} Developer(s)",
        f"- **Target Deadline:** {deadline}",
        f"- **Category:** {category}",
        f"- **Required Skills:** {skills}",
        "",
        "### 👤 Client & Network Details",
        f"- **Employer:** {client_name}",
        f"- **Location:** {client_location}",
        f"- **Posted Date:** {exact_posted} ({rel_posted})",
    ]

    # Milestones table if present
    if milestones and isinstance(milestones, list):
        lines.append("")
        lines.append("### 🚩 Contract Milestone Breakdown")
        for i, m in enumerate(milestones, start=1):
            m_title = m.get("title", f"Milestone #{i}")
            m_amt = m.get("amount", 0)
            m_desc = m.get("description", "")
            m_due = m.get("dueDate", "")
            m_status = str(m.get("status", "pending")).title()
            due_str = f" • Due: {m_due[:10]}" if m_due else ""
            lines.append(f"**{i}. {m_title}** — `${m_amt:,}` ({m_status}{due_str})")
            if m_desc:
                lines.append(f"   _{m_desc}_")

    lines.append("")
    lines.append(f"🔗 **Apply on FreelanceXchain:** {job_url}")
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
