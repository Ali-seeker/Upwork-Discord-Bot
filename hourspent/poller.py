"""
hourspent/poller.py — Background polling loop for Hourspent marketplace projects.
Routes all verified jobs to a single dedicated #hourspent channel.
"""

import asyncio
import hashlib
import discord
from discord.ext import commands, tasks

from hourspent.config import (
    TRACKED_QUERIES,
    POLL_INTERVAL_SECONDS,
    JOBS_PER_PAGE,
    CHANNEL_ID,
    set_channel_id,
)
from hourspent.scraper import HourspentScraper
from hourspent.formatter import (
    format_hourspent_job_message,
    format_hourspent_thread_details,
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


class HourspentPoller(commands.Cog):
    def __init__(self, bot: commands.Bot, scraper: HourspentScraper = None):
        self.bot = bot
        self.scraper = scraper or HourspentScraper()
        self.channel: discord.TextChannel | None = None

    def cog_load(self):
        if not self.poll_hourspent.is_running():
            self.poll_hourspent.start()
        if not self.db_cleanup_task.is_running():
            self.db_cleanup_task.start()

    def cog_unload(self):
        self.poll_hourspent.cancel()
        self.db_cleanup_task.cancel()

    @tasks.loop(hours=24)
    async def db_cleanup_task(self):
        logger.info("🧹 Running daily DB cleanup for Hourspent...")
        cleanup_old_jobs(days=14, platform="hourspent")

    async def _resolve_channel(self) -> discord.TextChannel | None:
        """Resolves or creates the single dedicated #hourspent channel."""
        if self.channel:
            return self.channel

        self.channel = await get_or_create_platform_channel(
            bot=self.bot,
            platform_name="hourspent",
            preferred_channel_id=CHANNEL_ID,
            save_id_callback=set_channel_id,
        )
        return self.channel

    @tasks.loop(seconds=POLL_INTERVAL_SECONDS)
    async def poll_hourspent(self):
        channel = await self._resolve_channel()
        if channel is None:
            logger.warning("[HOURSPENT] Cannot poll: single #hourspent channel not resolved yet.")
            return

        total_queries = len(TRACKED_QUERIES)
        logger.info(
            f"[HOURSPENT] 🚀 Starting poll cycle across {total_queries} queries (Channel: #{channel.name})"
        )

        total_new_count = 0

        for query_config in TRACKED_QUERIES:
            if self.bot.is_closed():
                break

            search_query = query_config.get("query", "")
            url_source = query_config.get(
                "url", f"https://hourspent.com/marketplace?text={search_query}"
            )
            label = query_config.get("label", search_query or "Automation")

            logger.info(f"[HOURSPENT] [Step 1/5] 🔍 Scanning query: '{label}' (Batch limit: {JOBS_PER_PAGE} projects)...")

            try:
                jobs = await asyncio.to_thread(self.scraper.fetch_jobs, search_query, JOBS_PER_PAGE)
            except Exception as e:
                logger.warning(f"[HOURSPENT] ⚠️ Error fetching Hourspent projects for '{label}': {e}")
                global_state["errors_last_hour"] += 1
                await wait_for_internet_connection(check_interval=10.0)
                continue

            if not jobs:
                logger.info(f"[HOURSPENT] [Step 2/5] ℹ️ No projects returned for '{label}'.")
                await asyncio.sleep(1)
                continue

            logger.info(f"[HOURSPENT] [Step 2/5] 🌐 Received {len(jobs)} projects from Hourspent API")
            logger.info(f"[HOURSPENT] [Step 3/5] 🗄️ Checking {len(jobs)} projects against 'hourspent_jobs' table...")
            new_count = 0

            for job in jobs:
                if self.bot.is_closed():
                    break

                job_id = job.get("job_id", "")
                title = job.get("title", "Untitled")
                description = job.get("description", "")
                budget = job.get("budget", "")

                try:
                    # Content hash for duplicate / update detection
                    content_str = f"{title}|{description}|{budget}"
                    current_hash = hashlib.sha256(content_str.encode("utf-8")).hexdigest()

                    # Deduplication check
                    if is_job_duplicate(job_id, current_hash, platform="hourspent"):
                        continue

                    # Auto-translate foreign projects to English
                    job = await asyncio.to_thread(translate_job_to_english, job)
                    title = job.get("title", title)
                    description = job.get("description", description)

                    old_hash = get_job_hash(job_id, url_source, platform="hourspent")
                    is_new = old_hash is None
                    is_updated = (not is_new) and (old_hash != current_hash)

                    if not is_new and not is_updated:
                        continue

                    # Centralized quality filter
                    eligible, reason = is_job_eligible(job, platform="hourspent")
                    if not eligible:
                        logger.info(f"[HOURSPENT] [Step 4/5] ⏭️ Ignored project '{job_id}' ({reason})")
                        save_job(job, url_source, current_hash, platform="hourspent")
                        continue

                    new_count += 1
                    total_new_count += 1

                    # Discord Embed & Content
                    content, embed = format_hourspent_job_message(
                        job, is_updated=is_updated, query_label=label
                    )

                    # Post to #hourspent channel
                    sent_msg = await send_with_retry(channel.send, content=content, embed=embed)
                    save_job(job, url_source, current_hash, platform="hourspent")
                    if "jobs_posted_last_hour" in global_state:
                        global_state["jobs_posted_last_hour"] += 1

                    logger.info(
                        f"[HOURSPENT] [Step 5/5] 📢 Posted {'updated' if is_updated else 'new'} project "
                        f"'{title[:45]}...' to #{channel.name} [ID: {job_id}]"
                    )

                    # Detail discussion thread
                    if sent_msg:
                        try:
                            thread_title = f"Details - {title[:80]}"
                            thread = await sent_msg.create_thread(
                                name=thread_title,
                                auto_archive_duration=1440,
                            )
                            thread_body = format_hourspent_thread_details(job)
                            chunks = split_message(thread_body, limit=1900)
                            for chunk in chunks:
                                await send_with_retry(thread.send, content=chunk)
                        except Exception as thread_err:
                            logger.warning(
                                f"[HOURSPENT] Could not create thread for project {job_id}: {thread_err}"
                            )

                    await asyncio.sleep(2)

                except Exception as job_err:
                    logger.error(
                        f"[HOURSPENT] ❌ Error processing project {job_id}: {job_err}",
                        exc_info=True,
                    )
                    continue

            logger.info(
                f"[HOURSPENT] Finished '{label}': {new_count} new/updated projects sent to #{channel.name}."
            )
            await asyncio.sleep(2)

        global_state["last_poll_time"] = discord.utils.utcnow().isoformat()
        db_total = get_job_count(platform="hourspent")
        logger.info(
            f"[HOURSPENT] 🏁 Poll cycle complete. Total new projects this cycle: {total_new_count}. "
            f"Total in hourspent_jobs DB: {db_total}."
        )

    @poll_hourspent.before_loop
    async def before_poll(self):
        await self.bot.wait_until_ready()
        await wait_for_platform_stagger(self.bot, platform_name="hourspent")

    @poll_hourspent.error
    async def on_poll_error(self, error):
        await handle_loop_exception("hourspent", error, self.poll_hourspent)
