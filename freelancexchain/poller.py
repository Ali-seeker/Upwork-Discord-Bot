"""
freelancexchain/poller.py — Background polling loop for FreelanceXchain projects.
Routes all verified projects to a single dedicated #freelancexchain channel.
"""

import asyncio
import hashlib
import discord
from discord.ext import commands, tasks

from freelancexchain.config import (
    TRACKED_QUERIES,
    POLL_INTERVAL_SECONDS,
    JOBS_PER_PAGE,
    CHANNEL_ID,
    set_channel_id,
)
from freelancexchain.scraper import FreelanceXchainScraper
from freelancexchain.formatter import (
    format_freelancexchain_job_message,
    format_freelancexchain_thread_details,
)
from db import save_job, get_job_count, cleanup_old_jobs, get_job_hash, is_job_duplicate
from utils.translator import translate_job_to_english
from utils.discord_helpers import send_with_retry, split_message, get_or_create_platform_channel
from utils.job_filter import is_job_eligible
from utils.scaling import wait_for_platform_stagger
from utils.resilience import wait_for_internet_connection, handle_loop_exception
from monitor import global_state
from logger import get_logger

logger = get_logger(__name__)


class FreelanceXchainPoller(commands.Cog):
    def __init__(self, bot: commands.Bot, scraper: FreelanceXchainScraper = None):
        self.bot = bot
        self.scraper = scraper or FreelanceXchainScraper()
        self.channel: discord.TextChannel | None = None

    def cog_load(self):
        if not self.poll_freelancexchain.is_running():
            self.poll_freelancexchain.start()
        if not self.db_cleanup_task.is_running():
            self.db_cleanup_task.start()

    def cog_unload(self):
        self.poll_freelancexchain.cancel()
        self.db_cleanup_task.cancel()

    @tasks.loop(hours=24)
    async def db_cleanup_task(self):
        logger.info("🧹 Running daily DB cleanup for FreelanceXchain...")
        cleanup_old_jobs(days=14, platform="freelancexchain")

    async def _resolve_channel(self) -> discord.TextChannel | None:
        """Resolves or creates the single dedicated #freelancexchain channel."""
        if self.channel:
            return self.channel

        self.channel = await get_or_create_platform_channel(
            bot=self.bot,
            platform_name="freelancexchain",
            preferred_channel_id=CHANNEL_ID,
            save_id_callback=set_channel_id,
        )
        return self.channel

    @tasks.loop(seconds=POLL_INTERVAL_SECONDS)
    async def poll_freelancexchain(self):
        channel = await self._resolve_channel()
        if channel is None:
            logger.warning("[FREELANCEXCHAIN] Cannot poll: single #freelancexchain channel not resolved yet.")
            return

        total_queries = len(TRACKED_QUERIES)
        logger.info(
            f"[FREELANCEXCHAIN] 🚀 Starting poll cycle across {total_queries} queries (Channel: #{channel.name})"
        )

        total_new_count = 0

        for query_config in TRACKED_QUERIES:
            if self.bot.is_closed():
                break

            search_query = query_config.get("query", "")
            url_source = query_config.get(
                "url", f"https://www.freelancexchain.works/projects?q={search_query}"
            )
            label = query_config.get("label", search_query or "Automation")

            logger.info(f"[FREELANCEXCHAIN] [Step 1/5] 🔍 Scanning query: '{label}' (Batch limit: {JOBS_PER_PAGE} jobs)...")

            try:
                jobs = await asyncio.to_thread(self.scraper.fetch_jobs, search_query, JOBS_PER_PAGE)
            except Exception as e:
                logger.warning(f"[FREELANCEXCHAIN] ⚠️ Error fetching FreelanceXchain jobs for '{label}': {e}")
                global_state["errors_last_hour"] += 1
                await wait_for_internet_connection(check_interval=10.0)
                continue

            if not jobs:
                logger.info(f"[FREELANCEXCHAIN] [Step 2/5] ℹ️ No jobs returned for '{label}'.")
                await asyncio.sleep(1)
                continue

            logger.info(f"[FREELANCEXCHAIN] [Step 2/5] 🌐 Received {len(jobs)} projects from FreelanceXchain")
            logger.info(f"[FREELANCEXCHAIN] [Step 3/5] 🗄️ Checking {len(jobs)} projects against 'freelancexchain_jobs' table...")
            new_count = 0

            for job in jobs:
                if self.bot.is_closed():
                    break

                job_id = job.get("job_id", "")
                title = job.get("title", "Untitled")
                description = job.get("description", "")
                budget = job.get("budget", "")

                try:
                    hash_input = f"{title}|{description}|{budget}".encode("utf-8")
                    current_hash = hashlib.sha256(hash_input).hexdigest()

                    stored_hash = get_job_hash(job_id, url_source, platform="freelancexchain")

                    # Check multi-level deduplication
                    if is_job_duplicate(job_id, current_hash, platform="freelancexchain"):
                        continue

                    # Auto-translate foreign projects to English
                    job = await asyncio.to_thread(translate_job_to_english, job)
                    title = job.get("title", title)
                    description = job.get("description", description)

                    # Centralized quality filter (evaluated via utils.job_filter)
                    eligible, reason = is_job_eligible(job, platform="freelancexchain")
                    if not eligible:
                        save_job(job, url_source, current_hash, platform="freelancexchain")
                        logger.info(f"[FREELANCEXCHAIN] ⏭️ Ignored project '{job_id}' ({reason})")
                        continue

                    is_updated = (stored_hash is not None and stored_hash != current_hash)

                    # Step 4/5: Save to platform database table
                    save_job(job, url_source, current_hash, platform="freelancexchain")
                    prefix = "🔄 [UPDATE]" if is_updated else "✨ [NEW]"
                    logger.info(f"[FREELANCEXCHAIN] [Step 4/5] 💾 {prefix} Saved to 'freelancexchain_jobs': {job_id} | {title[:40]}")

                    # Step 5/5: Format and send to single channel
                    content, embed = format_freelancexchain_job_message(
                        job, is_updated=is_updated, query_label=label
                    )
                    message = await send_with_retry(channel.send, content=content, embed=embed)

                    # Create and populate detail thread
                    thread_name = f"FreelanceXchain: {title}"[:100]
                    thread = await channel.create_thread(
                        name=thread_name,
                        message=message,
                        auto_archive_duration=1440,
                    )
                    thread_body = format_freelancexchain_thread_details(job)
                    for chunk in split_message(thread_body, limit=2000):
                        await send_with_retry(thread.send, content=chunk)

                    logger.info(f"[FREELANCEXCHAIN] [Step 5/5] 🧵 Thread created & details posted: '{thread_name}'")
                    new_count += 1
                    total_new_count += 1
                    if "jobs_posted_last_hour" in global_state:
                        global_state["jobs_posted_last_hour"] += 1
                    await asyncio.sleep(1.5)

                except Exception as e:
                    err_msg = str(e)
                    if any(x in err_msg for x in ["Server disconnected", "ConnectionResetError", "WinError", "TimeoutError"]):
                        logger.warning(f"[FREELANCEXCHAIN] ⚠️ Network/Discord connection error processing job {job_id}: {e}")
                    else:
                        logger.error(f"[FREELANCEXCHAIN] Failed processing job {job_id}: {e}")
                    continue

            logger.info(f"[FREELANCEXCHAIN] Finished query '{label}'. New projects posted: {new_count}")

        db_count = get_job_count(platform="freelancexchain")
        logger.info(
            f"[FREELANCEXCHAIN] ✅ Cycle complete. Posted: {total_new_count} projects | Total in DB: {db_count}"
        )

    @poll_freelancexchain.before_loop
    async def before_poll(self):
        await self.bot.wait_until_ready()
        await wait_for_platform_stagger(self.bot, platform_name="freelancexchain")

    @poll_freelancexchain.error
    async def on_poll_error(self, error):
        await handle_loop_exception("freelancexchain", error, self.poll_freelancexchain)
