"""
devoffer/poller.py — Background polling loop for DevOffer freelance projects.
Sends all scraped projects to a single dedicated #devoffer channel.
"""

import asyncio
import hashlib
import discord
from discord.ext import commands, tasks

from devoffer.config import (
    TRACKED_QUERIES,
    POLL_INTERVAL_SECONDS,
    JOBS_PER_PAGE,
    CHANNEL_ID,
    set_channel_id,
)
from devoffer.scraper import DevOfferScraper
from devoffer.formatter import format_devoffer_job_message, format_devoffer_thread_details
from db import save_job, get_job_count, cleanup_old_jobs, get_job_hash, is_job_duplicate
from utils.translator import translate_job_to_english
from utils.discord_helpers import send_with_retry, split_message, get_or_create_platform_channel
from utils.job_filter import is_job_eligible
from utils.scaling import wait_for_platform_stagger
from utils.resilience import wait_for_internet_connection, handle_loop_exception
from monitor import global_state
from logger import get_logger

logger = get_logger(__name__)


class DevOfferPoller(commands.Cog):
    def __init__(self, bot: commands.Bot, scraper: DevOfferScraper = None):
        self.bot = bot
        self.scraper = scraper or DevOfferScraper()
        self.channel: discord.TextChannel | None = None

    def cog_load(self):
        if not self.poll_devoffer.is_running():
            self.poll_devoffer.start()
        if not self.db_cleanup_task.is_running():
            self.db_cleanup_task.start()

    def cog_unload(self):
        self.poll_devoffer.cancel()
        self.db_cleanup_task.cancel()

    @tasks.loop(hours=24)
    async def db_cleanup_task(self):
        logger.info("🧹 Running daily DB cleanup for DevOffer...")
        cleanup_old_jobs(days=14, platform="devoffer")

    async def _resolve_channel(self) -> discord.TextChannel | None:
        """Resolves or creates the single dedicated #devoffer channel."""
        if self.channel:
            return self.channel

        self.channel = await get_or_create_platform_channel(
            bot=self.bot,
            platform_name="devoffer",
            preferred_channel_id=CHANNEL_ID,
            save_id_callback=set_channel_id,
        )
        return self.channel

    @tasks.loop(seconds=POLL_INTERVAL_SECONDS)
    async def poll_devoffer(self):
        channel = await self._resolve_channel()
        if channel is None:
            logger.warning("[DEVOFFER] Cannot poll: single #devoffer channel not resolved yet.")
            return

        total_queries = len(TRACKED_QUERIES)
        logger.info(
            f"[DEVOFFER] 🚀 Starting poll cycle across {total_queries} queries (Channel: #{channel.name})"
        )

        total_new_count = 0

        for query_config in TRACKED_QUERIES:
            if self.bot.is_closed():
                break

            search_query = query_config.get("query", "")
            url_source = query_config.get("url", f"https://www.devoffer.org/marketplace?search={search_query}")
            label = query_config.get("label", search_query or "Automation")

            logger.info(f"[DEVOFFER] [Step 1/5] 🔍 Scanning query: '{label}' (Batch limit: {JOBS_PER_PAGE} jobs)...")

            try:
                jobs = await asyncio.to_thread(self.scraper.fetch_jobs, search_query, JOBS_PER_PAGE)
            except Exception as e:
                logger.warning(f"[DEVOFFER] ⚠️ Error fetching DevOffer jobs for '{label}': {e}")
                global_state["errors_last_hour"] += 1
                await wait_for_internet_connection(check_interval=10.0)
                continue

            if not jobs:
                logger.info(f"[DEVOFFER] [Step 2/5] ℹ️ No jobs returned for '{label}'.")
                await asyncio.sleep(1)
                continue

            logger.info(f"[DEVOFFER] [Step 2/5] 🌐 Received {len(jobs)} projects from DevOffer")
            logger.info(f"[DEVOFFER] [Step 3/5] 🗄️ Checking {len(jobs)} projects against 'devoffer_jobs' table...")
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

                    # Deduplication check across all queries for the platform
                    if is_job_duplicate(job_id=job_id, content_hash=current_hash, platform="devoffer"):
                        continue

                    stored_hash = get_job_hash(job_id, url_source, platform="devoffer")

                    if stored_hash == current_hash:
                        continue

                    # Auto-translate foreign projects to English
                    job = await asyncio.to_thread(translate_job_to_english, job)
                    title = job.get("title", title)
                    description = job.get("description", description)

                    # Check mandatory freelance filter criteria
                    eligible, reason = is_job_eligible(job, platform="devoffer")
                    if not eligible:
                        save_job(job, url_source, current_hash, platform="devoffer")
                        logger.info(f"[DEVOFFER] ⏭️ Ignored project '{job_id}' ({reason})")
                        continue

                    is_updated = stored_hash is not None and stored_hash != ""
                    prefix = "🔄 [UPDATED]" if is_updated else "✨ [NEW]"

                    # Save to [devoffer_jobs] table in SQLite
                    save_job(job, url_source, current_hash, platform="devoffer")
                    logger.info(f"[DEVOFFER] [Step 4/5] 💾 {prefix} Saved to 'devoffer_jobs': {job_id} | {title[:50]}")

                    new_count += 1
                    total_new_count += 1
                    global_state["jobs_posted_last_hour"] += 1

                    content_text, embed = format_devoffer_job_message(
                        job, is_updated=is_updated, query_label=label
                    )
                    thread_name = f"DevOffer: {job.get('title', title)[:80]}"
                    thread = None

                    if isinstance(channel, discord.ForumChannel):
                        try:
                            thread_with_msg = await send_with_retry(
                                channel.create_thread,
                                name=thread_name,
                                content=content_text if content_text else None,
                                embed=embed,
                                auto_archive_duration=60,
                            )
                            if thread_with_msg:
                                thread = thread_with_msg.thread
                        except Exception as e:
                            logger.error(f"[DEVOFFER] Failed to create forum thread: {e}")
                            global_state["errors_last_hour"] += 1
                            continue
                    else:
                        sent_message = await send_with_retry(
                            channel.send, content=content_text if content_text else None, embed=embed
                        )
                        if sent_message is None:
                            logger.error(f"[DEVOFFER] Failed to post to #{channel.name}: {title[:40]}")
                            global_state["errors_last_hour"] += 1
                            continue

                        # Create detail thread under the sent message
                        try:
                            thread = await send_with_retry(
                                sent_message.create_thread,
                                name=thread_name,
                                auto_archive_duration=60,
                            )
                        except Exception as e:
                            logger.warning(f"[DEVOFFER] Could not create thread for '{title[:30]}': {e}")
                            thread = None

                    # Post detailed breakdown into the thread
                    if thread:
                        try:
                            thread_content = format_devoffer_thread_details(job)
                            chunks = split_message(thread_content, 1900)
                            for chunk in chunks:
                                await send_with_retry(thread.send, content=chunk)
                            logger.info(f"[DEVOFFER] [Step 5/5] 🧵 Thread created & details posted: '{thread.name}'")
                        except Exception as e:
                            logger.error(f"[DEVOFFER] Error posting details to thread: {e}")
                            global_state["errors_last_hour"] += 1
                    else:
                        logger.info(f"[DEVOFFER] [Step 5/5] 📢 Message posted to #{channel.name} (Thread skipped)")

                except Exception as e:
                    logger.error(f"[DEVOFFER] Error processing project {job_id}: {e}")
                    global_state["errors_last_hour"] += 1

                await asyncio.sleep(1.5)

            logger.info(f"[DEVOFFER] Finished query '{label}'. New projects posted: {new_count}")
            await asyncio.sleep(2)

        try:
            total_db_count = get_job_count(platform="devoffer")
        except Exception:
            total_db_count = "N/A"

        logger.info(
            f"[DEVOFFER] ✅ Cycle complete. Posted: {total_new_count} projects | Total in DB: {total_db_count}"
        )

    @poll_devoffer.before_loop
    async def before_poll(self):
        await wait_for_platform_stagger(self.bot, platform_name="devoffer")

    @poll_devoffer.error
    async def on_poll_devoffer_error(self, error):
        await handle_loop_exception("devoffer", error, self.poll_devoffer)
