"""
soyfreelancer/formatter.py — Discord embed and thread layout for SoyFreelancer projects.
SoyFreelancer Signature Sky/Vibrant Blue theme (0x1890FF).
"""

import discord
from utils.discord_helpers import parse_posted_time
from utils.translator import TextTranslator
from logger import get_logger

logger = get_logger(__name__)

SOYFREELANCER_BRAND_COLOR = 0x1890FF  # SoyFreelancer Sky / Vibrant Blue
_translator = TextTranslator()


def format_soyfreelancer_job_message(
    job: dict, is_updated: bool = False, query_label: str = ""
) -> tuple[str, discord.Embed]:
    """
    Builds a formatted Discord embed for a SoyFreelancer project alert.
    """
    title = job.get("title", "Proyecto SoyFreelancer")
    job_url = job.get("url", "https://www.soyfreelancer.com/trabajos-freelance")
    budget = job.get("budget", "Abierto a negociación")
    skills = job.get("skills", [])
    description = job.get("description", "")
    posted_time = job.get("posted_time", "Recently")
    relative_posted = job.get("relative_posted", "")
    category = job.get("category", "")
    sub_category = job.get("sub_category", "")
    countries = job.get("countries", "América Latina / Global")
    project_type = job.get("project_type", "Proyecto Estándar")
    matched_query = query_label or job.get("query_label", "Automation")
    job_id = job.get("job_id", "")
    proposals_count = job.get("proposals_count", 0)

    # Auto-translate title preview if Spanish
    en_title = title
    try:
        translated_title, lang_code, was_translated = _translator.translate_to_english(title)
        if was_translated and translated_title:
            en_title = f"{title}\n*(EN: {translated_title})*"
    except Exception as e:
        logger.debug(f"[SOYFREELANCER] Title translation note: {e}")

    posted_dt, exact_posted, rel_calc = parse_posted_time(posted_time)
    display_rel = relative_posted if relative_posted else rel_calc

    desc_preview = description[:350].strip()
    if len(description) > 350:
        desc_preview += "..."

    embed = discord.Embed(
        title=title[:256],
        url=job_url,
        description=desc_preview if desc_preview else None,
        color=SOYFREELANCER_BRAND_COLOR,
    )

    embed.add_field(name="Exact Posted", value=exact_posted if exact_posted else posted_time, inline=True)
    embed.add_field(name="Relative", value=display_rel, inline=True)
    embed.add_field(name="💰 Presupuesto / Budget", value=f"{budget}", inline=True)

    # Proposals count & Project Type
    embed.add_field(
        name="📬 Postulantes / Proposals",
        value=f"📥 {proposals_count} propuestas",
        inline=True,
    )
    embed.add_field(name="🎯 Tipo de Proyecto", value=f"⭐ {project_type}", inline=True)
    embed.add_field(name="💳 Pago / Escrow", value="🛡️ SoyFreelancer Garantizado", inline=True)

    # Countries / Location
    embed.add_field(name="📍 Países / Location", value=f"🌎 {countries[:150]}", inline=True)

    # Category & Subcategory
    cat_display = category
    if sub_category and sub_category != category:
        cat_display = f"{category} / {sub_category}"
    if cat_display:
        embed.add_field(name="📂 Categoría", value=f"📁 {cat_display[:150]}", inline=True)

    if matched_query:
        embed.add_field(name="🏷️ Keyword", value=f"`{matched_query}`", inline=True)
    if job.get("plan_category"):
        embed.add_field(name="🎯 Plan Category", value=f"`{job.get('plan_category')}`", inline=True)

    # Skills tags
    if skills:
        skills_str = ", ".join(skills[:8])
        embed.add_field(name="🛠️ Habilidades Requeridas", value=f"`{skills_str}`"[:1024], inline=False)

    footer_text = f"SoyFreelancer • Mercado Freelance Latinoamérica • ID: {job_id}"
    embed.set_footer(text=footer_text[:2048])
    embed.timestamp = posted_dt if posted_dt else discord.utils.utcnow()

    content = "🔄 **[UPDATED]** Proyecto SoyFreelancer actualizado!" if is_updated else ""
    return content, embed


def format_soyfreelancer_thread_details(job: dict) -> str:
    """
    Builds a comprehensive markdown report for the project discussion thread.
    Contains 100% full un-truncated scope, English auto-translation, and direct link.
    """
    title = job.get("title", "Proyecto SoyFreelancer")
    job_url = job.get("url", "https://www.soyfreelancer.com/trabajos-freelance")
    description = job.get("description", "Sin descripción detallada.")
    budget = job.get("budget", "Abierto a negociación")
    posted_time = job.get("posted_time", "Recently")
    category = job.get("category", "")
    sub_category = job.get("sub_category", "")
    countries = job.get("countries", "América Latina / Global")
    skills = job.get("skills", [])
    job_id = job.get("job_id", "")
    project_type = job.get("project_type", "Proyecto Estándar")
    proposals_count = job.get("proposals_count", 0)

    # Auto-translate full description to English
    en_desc = ""
    try:
        translated_desc, _, was_tr = _translator.translate_to_english(description)
        if was_tr and translated_desc:
            en_desc = translated_desc
    except Exception as e:
        logger.debug(f"[SOYFREELANCER] Thread translation note: {e}")

    skills_formatted = ", ".join(skills) if skills else "No especificadas"
    cat_display = f"{category} / {sub_category}" if (sub_category and sub_category != category) else category

    lines = [
        f"## 📋 {title}",
        f"**Platform:** SoyFreelancer (Mercado Freelance Hispanoamérica)",
        f"**Project ID:** `{job_id}`",
        f"**Budget / Presupuesto:** {budget}",
        f"**Project Type:** {project_type}",
        f"**Proposals / Postulantes:** {proposals_count}",
        f"**Preferred Countries:** {countries}",
        f"**Category:** {cat_display}",
        f"**Client Escrow:** 🛡️ SoyFreelancer Secure Escrow",
        f"**Posted Time:** {posted_time}",
        f"**Direct URL:** {job_url}",
        "",
        "### 🛠️ Habilidades Requeridas / Skills",
        f"{skills_formatted}",
        "",
        "### 📝 Full Project Scope / Descripción Original (Español)",
        f"{description}",
    ]

    if en_desc:
        lines.extend([
            "",
            "### 🌐 English Translation (Auto-Translated)",
            f"{en_desc}",
        ])

    lines.extend([
        "",
        "---",
        f"🔗 **Ver proyecto y enviar propuesta en SoyFreelancer:** {job_url}",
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
