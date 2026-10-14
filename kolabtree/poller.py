"""
kolabtree/poller.py — Background polling loop for Kolabtree projects.
"""

import asyncio
import hashlib
import discord
from discord.ext import commands, tasks

import db
from logger import get_logger
from utils.translator import translate_job_to_english
from utils.discord_helpers import (
    get_or_create_platform_channel,
    send_with_retry,
    split_message,
    post_details_thread,
    sanitize_thread_name
)
from utils.scaling import (
    wait_for_platform_stagger,
    INTER_QUERY_DELAY_SECONDS,
    DEFAULT_SCALED_FETCH_INTERVAL
)
from utils.resilience import (
    wait_for_internet_connection,
    handle_loop_exception
)
from kolabtree.config import (
    load_config,
    get_channel_id,
    set_channel_id,
    get_tracked_queries
)
from kolabtree.scraper import fetch_jobs
from kolabtree.formatter import format_job_message, format_thread_details

logger = get_logger(__name__)


def compute_content_hash(job: dict) -> str:
    content = f"{job.get('title', '')}|{job.get('description', '')}|{job.get('budget', '')}"
    return hashlib.sha256(content.encode("utf-8")).hexdigest()


class KolabtreePoller(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot
        config = load_config()
        self.interval = config.get("fetch_interval", DEFAULT_SCALED_FETCH_INTERVAL)
        self.poll_kolabtree.change_interval(seconds=self.interval)
        self.poll_kolabtree.start()

    def cog_unload(self):
        self.poll_kolabtree.cancel()

    async def _resolve_channel(self) -> discord.TextChannel | None:
        preferred_id = get_channel_id()
        channel = await get_or_create_platform_channel(
            self.bot,
            platform_name="kolabtree",
            preferred_channel_id=preferred_id,
            save_id_callback=set_channel_id
        )
        return channel

    @tasks.loop(seconds=DEFAULT_SCALED_FETCH_INTERVAL)
    async def poll_kolabtree(self):
        logger.info("[KOLABTREE] 🚀 Starting polling cycle...")
        channel = await self._resolve_channel()
        if not channel:
            logger.error("[KOLABTREE] ❌ Cannot find or create #kolabtree channel. Skipping cycle.")
            return

        tracked_queries = get_tracked_queries()
        if not tracked_queries:
            tracked_queries = [{"query": "Automation", "label": "Automation"}]

        for q_entry in tracked_queries:
            query = q_entry.get("query", "")
            label = q_entry.get("label", query)

            logger.info(f"[KOLABTREE] 🔍 Polling query: '{query}' ({label})")

            try:
                jobs = await asyncio.to_thread(fetch_jobs, query)
            except Exception as e:
                logger.error(f"[KOLABTREE] ⚠️ Fetch error for '{query}': {e}")
                await wait_for_internet_connection(check_interval=10.0)
                continue

            new_count = 0
            for job in jobs:
                job_id = job.get("job_id", "")
                if not job_id:
                    continue

                content_hash = compute_content_hash(job)

                # Deduplication check across all queries for the platform
                if db.is_job_duplicate(job_id=job_id, content_hash=content_hash, platform="kolabtree"):
                    continue

                existing_hash = db.get_job_hash(job_id, query, platform="kolabtree")

                if existing_hash == content_hash:
                    continue

                # Auto-translate foreign projects to English
                job = await asyncio.to_thread(translate_job_to_english, job)

                is_updated = existing_hash is not None
                content, embed = format_job_message(job, is_updated=is_updated, query_label=label)

                try:
                    msg = await send_with_retry(channel, content=content, embed=embed)
                    if not msg:
                        continue

                    thread_name = sanitize_thread_name(f"🔬 {job.get('title', 'Kolabtree Project')}")
                    thread_body = format_thread_details(job)

                    await post_details_thread(
                        parent=msg,
                        thread_name=thread_name,
                        thread_text=thread_body,
                        archive_immediately=True
                    )

                    db.save_job(job, query, content_hash, platform="kolabtree")
                    new_count += 1
                    status_lbl = "UPDATED" if is_updated else "NEW"
                    logger.info(f"[KOLABTREE] 💾 ✨ [{status_lbl}] Saved and posted: {job_id} | {job.get('title', '')[:40]}")

                except discord.HTTPException as e:
                    if e.code == 50035 or e.status == 400:
                        logger.error(f"[KOLABTREE] ❌ Discord 50035/400 for job '{job_id}': {e}. Marking as seen to prevent retry loop.")
                        db.save_job(job, query, content_hash, platform="kolabtree")
                    else:
                        logger.error(f"[KOLABTREE] ❌ Discord HTTP error dispatching job '{job_id}': {e}")
                except Exception as e:
                    logger.error(f"[KOLABTREE] ❌ Error dispatching job '{job_id}' to Discord: {e}")

            logger.info(f"[KOLABTREE] ✅ Finished query '{query}': {new_count} new/updated projects posted.")
            await asyncio.sleep(INTER_QUERY_DELAY_SECONDS)

        logger.info("[KOLABTREE] 🏁 Polling cycle complete.")

    @poll_kolabtree.before_loop
    async def before_poll(self):
        await self.bot.wait_until_ready()
        await wait_for_platform_stagger(self.bot, platform_name="kolabtree")

    @poll_kolabtree.error
    async def on_poll_error(self, error):
        await handle_loop_exception("kolabtree", error, self.poll_kolabtree)
