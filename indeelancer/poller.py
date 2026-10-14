"""
indeelancer/poller.py — Background polling loop for Indeelancer freelance briefs.
Routes all verified jobs to a single dedicated #indeelancer channel.
"""

import asyncio
import hashlib
import discord
from discord.ext import commands, tasks

from indeelancer.config import (
    TRACKED_QUERIES,
    POLL_INTERVAL_SECONDS,
    JOBS_PER_PAGE,
    CHANNEL_ID,
    set_channel_id,
)
from indeelancer.scraper import IndeelancerScraper
from indeelancer.formatter import (
    format_indeelancer_job_message,
    format_indeelancer_thread_details,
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


class IndeelancerPoller(commands.Cog):
    def __init__(self, bot: commands.Bot, scraper: IndeelancerScraper = None):
        self.bot = bot
        self.scraper = scraper or IndeelancerScraper()
        self.channel: discord.TextChannel | None = None

    def cog_load(self):
        if not self.poll_indeelancer.is_running():
            self.poll_indeelancer.start()
        if not self.db_cleanup_task.is_running():
            self.db_cleanup_task.start()

    def cog_unload(self):
        self.poll_indeelancer.cancel()
        self.db_cleanup_task.cancel()

    @tasks.loop(hours=24)
    async def db_cleanup_task(self):
        logger.info("🧹 Running daily DB cleanup for Indeelancer...")
        cleanup_old_jobs(days=14, platform="indeelancer")

    async def _resolve_channel(self) -> discord.TextChannel | None:
        """Resolves or creates the single dedicated #indeelancer channel."""
        if self.channel:
            return self.channel

        self.channel = await get_or_create_platform_channel(
            bot=self.bot,
            platform_name="indeelancer",
            preferred_channel_id=CHANNEL_ID,
            save_id_callback=set_channel_id,
        )
        return self.channel

    @tasks.loop(seconds=POLL_INTERVAL_SECONDS)
    async def poll_indeelancer(self):
        channel = await self._resolve_channel()
        if channel is None:
            logger.warning("[INDEELANCER] Cannot poll: single #indeelancer channel not resolved yet.")
            return

        total_queries = len(TRACKED_QUERIES)
        logger.info(
            f"[INDEELANCER] 🚀 Starting poll cycle across {total_queries} queries (Channel: #{channel.name})"
        )

        total_new_count = 0

        for query_config in TRACKED_QUERIES:
            if self.bot.is_closed():
                break

            search_query = query_config.get("query", "")
            url_source = query_config.get(
                "url", f"https://www.indeelancer.com/find-work?search={search_query}"
            )
            label = query_config.get("label", search_query or "Automation")

            logger.info(f"[INDEELANCER] [Step 1/5] 🔍 Scanning query: '{label}' (Batch limit: {JOBS_PER_PAGE} briefs)...")

            try:
                jobs = await asyncio.to_thread(self.scraper.fetch_jobs, search_query, JOBS_PER_PAGE)
            except Exception as e:
                logger.warning(f"[INDEELANCER] ⚠️ Error fetching Indeelancer briefs for '{label}': {e}")
                global_state["errors_last_hour"] += 1
                await wait_for_internet_connection(check_interval=10.0)
                continue

            if not jobs:
                logger.info(f"[INDEELANCER] [Step 2/5] ℹ️ No briefs returned for '{label}'.")
                await asyncio.sleep(1)
                continue

            logger.info(f"[INDEELANCER] [Step 2/5] 🌐 Received {len(jobs)} briefs from Indeelancer API")
            logger.info(f"[INDEELANCER] [Step 3/5] 🗄️ Checking {len(jobs)} briefs against 'indeelancer_jobs' table...")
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
                    if is_job_duplicate(job_id, current_hash, platform="indeelancer"):
                        continue

                    # Auto-translate foreign projects to English
                    job = await asyncio.to_thread(translate_job_to_english, job)
                    title = job.get("title", title)
                    description = job.get("description", description)

                    old_hash = get_job_hash(job_id, url_source, platform="indeelancer")
                    is_new = old_hash is None
                    is_updated = (not is_new) and (old_hash != current_hash)

                    if not is_new and not is_updated:
                        continue

                    # Centralized quality filter
                    eligible, reason = is_job_eligible(job, platform="indeelancer")
                    if not eligible:
                        logger.info(f"[INDEELANCER] [Step 4/5] ⏭️ Ignored brief '{job_id}' ({reason})")
                        save_job(job, url_source, current_hash, platform="indeelancer")
                        continue

                    new_count += 1
                    total_new_count += 1

                    # Discord Embed & Content
                    content, embed = format_indeelancer_job_message(
                        job, is_updated=is_updated, query_label=label
                    )

                    # Post to #indeelancer channel
                    sent_msg = await send_with_retry(channel.send, content=content, embed=embed)
                    save_job(job, url_source, current_hash, platform="indeelancer")
                    if "jobs_posted_last_hour" in global_state:
                        global_state["jobs_posted_last_hour"] += 1

                    logger.info(
                        f"[INDEELANCER] [Step 5/5] 📢 Posted {'updated' if is_updated else 'new'} brief "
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
                            thread_body = format_indeelancer_thread_details(job)
                            chunks = split_message(thread_body, limit=1900)
                            for chunk in chunks:
                                await send_with_retry(thread.send, content=chunk)
                        except Exception as thread_err:
                            logger.warning(
                                f"[INDEELANCER] Could not create thread for brief {job_id}: {thread_err}"
                            )

                    await asyncio.sleep(2)

                except Exception as job_err:
                    logger.error(
                        f"[INDEELANCER] ❌ Error processing brief {job_id}: {job_err}",
                        exc_info=True,
                    )
                    continue

            logger.info(
                f"[INDEELANCER] Finished '{label}': {new_count} new/updated briefs sent to #{channel.name}."
            )
            await asyncio.sleep(2)

        global_state["last_poll_time"] = discord.utils.utcnow().isoformat()
        db_total = get_job_count(platform="indeelancer")
        logger.info(
            f"[INDEELANCER] 🏁 Poll cycle complete. Total new briefs this cycle: {total_new_count}. "
            f"Total in indeelancer_jobs DB: {db_total}."
        )

    @poll_indeelancer.before_loop
    async def before_poll(self):
        await self.bot.wait_until_ready()
        await wait_for_platform_stagger(self.bot, platform_name="indeelancer")

    @poll_indeelancer.error
    async def on_poll_error(self, error):
        await handle_loop_exception("indeelancer", error, self.poll_indeelancer)
