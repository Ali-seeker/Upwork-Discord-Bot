"""
freelancermap/poller.py — Background polling loop for Freelancermap IT projects.
Routes all verified jobs to a single dedicated #freelancermap channel.
"""

import asyncio
import hashlib
import re
import discord
from discord.ext import commands, tasks

from freelancermap.config import (
    TRACKED_QUERIES,
    POLL_INTERVAL_SECONDS,
    JOBS_PER_PAGE,
    CHANNEL_ID,
    set_channel_id,
)
from freelancermap.scraper import fetch_jobs
from freelancermap.formatter import (
    format_freelancermap_job_message,
    format_freelancermap_thread_details,
)
from db import save_job, get_job_count, cleanup_old_jobs, get_job_hash, is_job_duplicate
from utils.translator import translate_job_to_english
from utils.discord_helpers import send_with_retry, split_message, get_or_create_platform_channel, archive_thread_safely
from utils.job_filter import is_job_eligible
from utils.scaling import wait_for_platform_stagger
from utils.resilience import wait_for_internet_connection, handle_loop_exception
from monitor import global_state
from logger import get_logger

logger = get_logger(__name__)


class FreelancermapPollerCog(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot
        self.channel: discord.TextChannel | None = None

    def cog_load(self):
        if not self.poll_freelancermap.is_running():
            self.poll_freelancermap.start()
        if not self.db_cleanup_task.is_running():
            self.db_cleanup_task.start()

    def cog_unload(self):
        self.poll_freelancermap.cancel()
        self.db_cleanup_task.cancel()

    @tasks.loop(hours=24)
    async def db_cleanup_task(self):
        logger.info("🧹 Running daily DB cleanup for Freelancermap...")
        cleanup_old_jobs(days=14, platform="freelancermap")

    async def _resolve_channel(self) -> discord.TextChannel | None:
        """Resolves or creates the single dedicated #freelancermap channel."""
        if self.channel:
            return self.channel

        self.channel = await get_or_create_platform_channel(
            bot=self.bot,
            platform_name="freelancermap",
            preferred_channel_id=CHANNEL_ID,
            save_id_callback=set_channel_id,
        )
        return self.channel

    @tasks.loop(seconds=POLL_INTERVAL_SECONDS)
    async def poll_freelancermap(self):
        channel = await self._resolve_channel()
        if channel is None:
            logger.warning("[FREELANCERMAP] Cannot poll: single #freelancermap channel not resolved yet.")
            return

        total_queries = len(TRACKED_QUERIES)
        logger.info(
            f"[FREELANCERMAP] 🚀 Starting poll cycle across {total_queries} queries (Channel: #{channel.name})"
        )

        total_new_count = 0

        for q_entry in TRACKED_QUERIES:
            query = q_entry.get("query", "")
            label = q_entry.get("label", query)

            logger.info(
                f"[FREELANCERMAP] [Step 1/5] 🔍 Scanning query: '{label}' (Batch limit: {JOBS_PER_PAGE} jobs)..."
            )

            try:
                jobs = await asyncio.to_thread(fetch_jobs, query=query, limit=JOBS_PER_PAGE)
            except Exception as e:
                logger.warning(f"[FREELANCERMAP] ⚠️ Fetch error for query '{label}': {e}")
                await wait_for_internet_connection(check_interval=10.0)
                continue

            raw_count = len(jobs)
            logger.info(
                f"[FREELANCERMAP] [Step 2/5] 🌐 Scraped {raw_count} jobs from Freelancermap"
            )

            if not jobs:
                logger.info(f"[FREELANCERMAP] ⏭️ Cycle complete for '{label}': No jobs found.")
                continue

            logger.info(
                f"[FREELANCERMAP] [Step 3/5] 🗄️ Checking {raw_count} jobs against 'freelancermap_jobs' table..."
            )

            new_for_query = 0

            for job in jobs:
                job_id = str(job.get("id") or job.get("job_id") or "")
                title = job.get("title", "")
                desc = job.get("description", "")
                budget_str = job.get("budget", "")

                if not job_id:
                    continue

                content_str = f"{title}|{desc}|{budget_str}"
                current_hash = hashlib.sha256(content_str.encode("utf-8")).hexdigest()

                if is_job_duplicate(job_id, current_hash, platform="freelancermap"):
                    continue

                # Auto-translate foreign projects to English
                job = await asyncio.to_thread(translate_job_to_english, job)
                title = job.get("title", title)
                desc = job.get("description", desc)

                # Freelance Job Quality Filter
                eligible, reason = is_job_eligible(job, platform="freelancermap")
                if not eligible:
                    save_job(job, query, current_hash, platform="freelancermap")
                    logger.debug(f"[FREELANCERMAP] ⏭️ Ignored job '{job_id}' ({reason})")
                    continue

                content, embed = format_freelancermap_job_message(job, is_updated=False, query_label=label)
                main_msg = await send_with_retry(channel.send, content=content, embed=embed)

                if main_msg:
                    try:
                        clean_title = re.sub(r"[\r\n\t]+", " ", str(title)).strip()
                        thread_title = f"{clean_title[:85]}" if clean_title else f"Details - {job_id}"
                        thread = await send_with_retry(
                            main_msg.create_thread,
                            name=thread_title,
                            auto_archive_duration=60,
                        )
                        if thread:
                            thread_text = format_freelancermap_thread_details(job)
                            for chunk in split_message(thread_text, limit=1900):
                                await send_with_retry(thread.send, content=chunk)
                            await archive_thread_safely(thread)
                    except Exception as te:
                        logger.warning(
                            f"[FREELANCERMAP] ⚠️ Could not create thread for job '{job_id}': {te}"
                        )

                saved = save_job(job, query, current_hash, platform="freelancermap")
                if not saved:
                    continue

                logger.info(
                    f"[FREELANCERMAP] [Step 4/5] 💾 ✨ [NEW] Saved to 'freelancermap_jobs': {job_id} | {title[:60]}"
                )
                logger.info(f"[FREELANCERMAP] [Step 5/5] 💬 Sent to #{channel.name} with details thread")
                new_for_query += 1
                total_new_count += 1
                await asyncio.sleep(1.0)

            if new_for_query > 0:
                logger.info(
                    f"[FREELANCERMAP] ✅ Cycle complete for '{label}': {new_for_query} new jobs posted to #{channel.name}."
                )
            else:
                logger.info(
                    f"[FREELANCERMAP] ⏭️ Cycle complete for '{label}': No new unposted jobs."
                )

        global_state["freelancermap_jobs_count"] = get_job_count(platform="freelancermap")
        logger.info(
            f"[FREELANCERMAP] 🏁 Completed full poll cycle. Total new posted: {total_new_count}."
        )

    @poll_freelancermap.before_loop
    async def before_poll(self):
        await self.bot.wait_until_ready()
        await wait_for_platform_stagger(self.bot, platform_name="freelancermap")

    @poll_freelancermap.error
    async def on_poll_error(self, error):
        await handle_loop_exception("freelancermap", error, self.poll_freelancermap)
