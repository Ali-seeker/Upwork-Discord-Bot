"""
iworkfreelancer/formatter.py — Discord embed and thread layout for iWork Freelancer projects.
"""

from datetime import datetime, timezone
import discord
from utils.discord_helpers import parse_posted_time

IWORK_BRAND_COLOR = 0x00A86B  # iWork Emerald Green


def format_iwork_job_message(
    job: dict, is_updated: bool = False, query_label: str = ""
) -> tuple[str, discord.Embed]:
    """
    Builds a formatted Discord embed for an iWork Freelancer project alert.
    """
    title = job.get("title", "Untitled iWork Project")
    job_url = job.get("url", "https://www.iworkfreelancer.com/jobs")
    budget = job.get("budget", "Not specified")
    skills = job.get("skills", "Automation")
    description = job.get("description", "")
    posted_time = job.get("posted_time", "Recently")
    client_name = job.get("client_name", "iWork Client")
    client_location = job.get("client_location", "Global")
    category = job.get("category", "")
    timeline = job.get("timeline", "")
    project_type = job.get("project_type", "Fixed")
    payment_verified = job.get("payment_verified", True)
    proposals_count = job.get("proposals_count", 0)
    experience_level = job.get("experience_level", "Intermediate")
    matched_query = query_label or job.get("query_label", "Automation")

    posted_dt, exact_posted, rel_posted = parse_posted_time(posted_time)

    desc_preview = description[:350].strip()
    if len(description) > 350:
        desc_preview += "..."

    embed = discord.Embed(
        title=title[:256],
        url=job_url,
        description=desc_preview if desc_preview else None,
        color=IWORK_BRAND_COLOR,
    )

    embed.add_field(name="Exact Posted", value=exact_posted, inline=True)
    embed.add_field(name="Relative", value=rel_posted, inline=True)
    embed.add_field(name="💰 Budget", value=budget, inline=True)

    # Compulsory: Proposals
    embed.add_field(name="📬 Proposals", value=f"📥 {proposals_count} proposals", inline=True)

    # Compulsory: Skill Level
    embed.add_field(name="🎯 Skill Level", value=f"🟡 {experience_level}", inline=True)

    # Compulsory: Client Information
    client_str = client_name
    if client_location and client_location.lower() != "global":
        client_str += f" ({client_location})"
    client_str += " • 💳 Verified" if payment_verified else " • ⚠️ Unverified"
    embed.add_field(name="👤 Client Info", value=client_str[:1024], inline=True)

    if timeline and timeline.lower() != "not specified":
        embed.add_field(name="⏱️ Timeline", value=f"📅 {timeline}", inline=True)

    if project_type:
        embed.add_field(name="📌 Type", value=f"💼 {project_type}", inline=True)

    if matched_query:
        embed.add_field(name="🏷️ Keyword", value=f"`{matched_query}`", inline=True)
    if job.get("plan_category"):
        embed.add_field(name="🎯 Plan Category", value=f"`{job.get('plan_category')}`", inline=True)

    if category:
        embed.add_field(name="📂 Category", value=f"📁 {category}", inline=True)

    if skills:
        embed.add_field(name="🛠️ Skills / Tags", value=skills[:1024], inline=False)

    job_id = job.get("job_id", "")
    footer_text = f"iWork Freelancer • Project ID: {job_id}"
    embed.set_footer(text=footer_text[:2048])
    embed.timestamp = posted_dt if posted_dt else discord.utils.utcnow()

    content = "🔄 **[UPDATED]** iWork Freelancer project updated!" if is_updated else ""
    return content, embed


def format_iwork_thread_details(job: dict) -> str:
    """
    Builds a detailed Markdown message for the project's discussion thread with full, untruncated data.
    """
    title = job.get("title", "Untitled iWork Project")
    job_url = job.get("url", "https://www.iworkfreelancer.com/jobs")
    description = job.get("description", "No description provided.")
    budget = job.get("budget", "Not specified")
    skills = job.get("skills", "None specified")
    category = job.get("category", "General")
    timeline = job.get("timeline", "Not specified")
    project_type = job.get("project_type", "Fixed")
    posted_time = job.get("posted_time", "Recently")
    client_name = job.get("client_name", "iWork Client")
    client_location = job.get("client_location", "Global")
    payment_verified = job.get("payment_verified", True)
    proposals_count = job.get("proposals_count", 0)
    experience_level = job.get("experience_level", "Intermediate")
    matched_query = job.get("query_label", "Automation")
    job_id = job.get("job_id", "N/A")

    _, exact_posted, rel_posted = parse_posted_time(posted_time)

    lines = [
        f"## 🌐 [{title}]({job_url})",
        "",
        "### 👤 Client Profile",
        f"- **Client Name:** {client_name}",
        f"- **Location / Base:** {client_location}",
        f"- **Payment Status:** {'💳 Verified (Escrow / Platform Connected)' if payment_verified else '⚠️ Unverified'}",
        "",
        "### 📋 Project Specifications",
        f"- **Budget / Compensation:** {budget}",
        f"- **Project Type:** {project_type}",
        f"- **Proposals / Applications:** {proposals_count} proposals",
        f"- **Required Experience Level:** {experience_level}",
        f"- **Project Category:** {category}",
        f"- **Estimated Timeline:** {timeline}",
        f"- **Skill Tags:** {skills}",
        f"- **Platform Project ID:** `{job_id}`",
        f"- **Matched Keyword Filter:** `{matched_query}`",
        f"- **Posted Time:** {exact_posted} ({rel_posted})",
        "",
        "### 📝 Full Project Description",
        description,
        "",
        f"👉 [**Apply / View Project on iWork Freelancer**]({job_url})",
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
