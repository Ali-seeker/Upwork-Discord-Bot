"""
vintepila/formatter.py — Discord embed and thread layout for 20Pila / VintePila freelance projects.
VintePila Signature Violet/Purple theme (0x5E17EB).
"""

import discord
from utils.discord_helpers import parse_posted_time
from utils.translator import TextTranslator
from logger import get_logger

logger = get_logger(__name__)

VINTEPILA_BRAND_COLOR = 0x5E17EB  # VintePila Signature Purple / Violet
_translator = TextTranslator()


def format_vintepila_job_message(
    job: dict, is_updated: bool = False, query_label: str = ""
) -> tuple[str, discord.Embed]:
    """
    Builds a formatted Discord embed for a 20Pila / VintePila project alert.
    """
    title = job.get("title", "Projeto VintePila")
    job_url = job.get("url", "https://www.vintepila.com.br/trabalhos-freelance/")
    budget = job.get("budget", "R$ 20,00")
    skills = job.get("skills", "")
    description = job.get("description", "")
    posted_time = job.get("posted_time", "Recentemente")
    deadline = job.get("deadline", "A combinar")
    proposals_count = job.get("proposals_count", 0)
    experience_level = job.get("experience_level", "Intermediate")
    matched_query = query_label or job.get("query_label", "Automation")
    job_id = job.get("job_id", "")

    # Auto-translate title preview if Portuguese
    en_title = title
    try:
        translated_title, lang_code, was_translated = _translator.translate_to_english(title)
        if was_translated and translated_title:
            en_title = f"{title}\n*(EN: {translated_title})*"
    except Exception as e:
        logger.debug(f"[20PILA] Translation note: {e}")

    posted_dt, exact_posted, rel_posted = parse_posted_time(posted_time)

    desc_preview = description[:350].strip()
    if len(description) > 350:
        desc_preview += "..."

    embed = discord.Embed(
        title=title[:256],
        url=job_url,
        description=desc_preview if desc_preview else None,
        color=VINTEPILA_BRAND_COLOR,
    )

    embed.add_field(name="Exact Posted", value=exact_posted, inline=True)
    embed.add_field(name="Relative", value=rel_posted, inline=True)
    embed.add_field(name="💰 Budget / Orçamento", value=f"{budget}", inline=True)

    # Proposals count
    embed.add_field(
        name="📬 Candidatos / Proposals",
        value=f"📥 {proposals_count} candidatos",
        inline=True,
    )

    # Skill Level & Escrow
    embed.add_field(name="🎯 Skill Level", value=f"🟡 {experience_level}", inline=True)
    embed.add_field(name="💳 Pagamento / Escrow", value="🛡️ Garantia VintePila (Verificado)", inline=True)

    # Delivery Deadline
    embed.add_field(name="⏱️ Prazo de Entrega", value=f"🚚 {deadline}", inline=True)

    # Client Info & Country
    client_name = job.get("client_name", "Cliente VintePila")
    client_location = job.get("client_location", "Brasil (VintePila)")
    embed.add_field(name="👤 Cliente / Local", value=f"🇧🇷 {client_name} • {client_location}", inline=True)

    if matched_query:
        embed.add_field(name="🏷️ Keyword", value=f"`{matched_query}`", inline=True)
    if job.get("plan_category"):
        embed.add_field(name="🎯 Plan Category", value=f"`{job.get('plan_category')}`", inline=True)

    if skills and skills != "Padrão":
        embed.add_field(name="🏷️ Badges / Destaques", value=skills[:1024], inline=False)

    footer_text = f"20Pila / VintePila • Mercado de Serviços Freelance • ID: {job_id}"
    embed.set_footer(text=footer_text[:2048])
    embed.timestamp = posted_dt if posted_dt else discord.utils.utcnow()

    content = "🔄 **[UPDATED]** Projeto 20Pila atualizado!" if is_updated else ""
    return content, embed


def format_vintepila_thread_details(job: dict) -> str:
    """
    Builds a comprehensive markdown report for the project discussion thread.
    Contains 100% full un-truncated scope, English auto-translation, and direct link.
    """
    title = job.get("title", "Projeto VintePila")
    job_url = job.get("url", "https://www.vintepila.com.br/trabalhos-freelance/")
    description = job.get("description", "Sem descrição fornecida.")
    budget = job.get("budget", "R$ 20,00")
    posted_time = job.get("posted_time", "Recentemente")
    deadline = job.get("deadline", "A combinar")
    skills = job.get("skills", "Serviços Digitais")
    job_id = job.get("job_id", "")
    proposals_count = job.get("proposals_count", 0)

    # Auto-translate full description to English
    en_desc = ""
    try:
        translated_desc, _, was_tr = _translator.translate_to_english(description)
        if was_tr and translated_desc:
            en_desc = translated_desc
    except Exception as e:
        logger.debug(f"[20PILA] Thread translation note: {e}")

    lines = [
        f"## 📋 {title}",
        f"**Platform:** 20Pila / VintePila (Mercado Freelance Brasil)",
        f"**Project ID:** `{job_id}`",
        f"**Budget / Orçamento:** {budget}",
        f"**Delivery Deadline / Prazo:** {deadline}",
        f"**Proposals / Candidatos:** {proposals_count}",
        f"**Client Escrow:** 🛡️ VintePila Escrow Guaranteed",
        f"**Posted Time:** {posted_time}",
        f"**Direct URL:** {job_url}",
        "",
        "### 🏷️ Badges & Categorias",
        f"{skills}",
        "",
        "### 📝 Full Project Scope / Descrição Original (PT-BR)",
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
        f"🔗 **Ver projeto no VintePila:** {job_url}",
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
