"""
utils/discord_helpers.py — Shared Discord utilities across all freelancing platforms.
"""

import asyncio
import re
from datetime import datetime, timezone
import aiohttp
import discord
from logger import get_logger

logger = get_logger(__name__)


async def recover_active_threads_limit(guild: discord.Guild, target_archive_count: int = 100) -> int:
    """
    Recovers from Discord error 160006 (Maximum active threads reached)
    by archiving the oldest active threads in the guild.
    Archived threads remain readable and unarchive if replied to,
    but count as 0 against Discord's 1,000 active thread limit.
    """
    if not guild:
        return 0
    archived_count = 0
    try:
        active = list(guild.active_threads)
        if not active:
            for ch in guild.text_channels:
                active.extend(ch.threads)

        # Sort by ID (oldest snowflakes first)
        active.sort(key=lambda t: t.id)

        for thread in active[:target_archive_count]:
            try:
                if not thread.archived:
                    await thread.edit(archived=True)
                    archived_count += 1
            except Exception as te:
                logger.debug(f"Could not archive thread {thread.id}: {te}")
        logger.info(
            f"🧹 [JANITOR] Archived {archived_count} active threads in guild '{guild.name}' to recover active thread capacity."
        )
    except Exception as e:
        logger.error(f"Error during active threads recovery on guild '{guild.name}': {e}")
    return archived_count


async def archive_thread_safely(thread: discord.Thread | None):
    """
    Archives a thread immediately after posting details so it does not count
    towards Discord's 1,000 active thread limit.
    """
    if not thread:
        return
    try:
        if not getattr(thread, "archived", False):
            await thread.edit(archived=True)
    except Exception as e:
        logger.debug(f"Could not auto-archive thread {getattr(thread, 'id', '?')}: {e}")


def sanitize_thread_name(name: str, max_length: int = 100) -> str:
    """
    Sanitizes a thread name for Discord:
    - Replaces colons with hyphens
    - Replaces newlines/tabs
    - Strips excess whitespace
    - Clamps strictly to 100 characters (Discord limit)
    - Fallback to 'Project Details' if empty
    """
    if not name:
        return "Project Details"
    clean = str(name).replace(":", " - ").replace("\n", " ").replace("\r", " ").replace("\t", " ").strip()
    clean = re.sub(r"\s+", " ", clean)
    if len(clean) > max_length:
        clean = clean[:max_length - 3].rstrip() + "..."
    return clean if clean else "Project Details"


async def send_with_retry(coro_func, *args, max_retries: int = 3, **kwargs):
    """
    Execute a Discord API coroutine with automatic retry on rate limiting (HTTP 429)
    and automatic recovery on active thread limit (HTTP 400 / error code 160006).
    Accepts either a coroutine function (e.g. channel.send) or a channel/thread object directly.
    """
    if hasattr(coro_func, "send") and callable(getattr(coro_func, "send")):
        coro_func = coro_func.send

    # Auto-sanitize thread name if passed to create_thread
    if "name" in kwargs and isinstance(kwargs["name"], str):
        kwargs["name"] = sanitize_thread_name(kwargs["name"], max_length=100)

    for attempt in range(max_retries):
        try:
            return await coro_func(*args, **kwargs)
        except (ConnectionResetError, OSError, discord.ConnectionClosed, asyncio.TimeoutError, aiohttp.ClientError) as ne:
            logger.warning(
                f"Discord network/socket interruption ({type(ne).__name__}: {ne}) -- retrying in 2.0s (attempt {attempt + 1}/{max_retries})..."
            )
            await asyncio.sleep(2.0)
            continue
        except discord.HTTPException as e:
            if e.status == 429:
                retry_after = getattr(e, "retry_after", 5.0)
                logger.warning(
                    f"Discord 429 rate limit -- waiting {retry_after:.1f}s (attempt {attempt + 1}/{max_retries})"
                )
                await asyncio.sleep(retry_after)
            elif e.status == 400 and (
                getattr(e, "code", None) == 160006
                or "160006" in str(e)
                or "maximum number of active threads" in str(e).lower()
            ):
                guild = None
                self_obj = getattr(coro_func, "__self__", None)
                if self_obj:
                    guild = getattr(self_obj, "guild", None)
                if not guild:
                    for arg in args:
                        if hasattr(arg, "guild"):
                            guild = arg.guild
                            break
                if guild:
                    logger.warning(
                        f"🚨 Discord 160006 limit hit on '{guild.name}'. Auto-recovering by archiving oldest threads (attempt {attempt + 1}/{max_retries})..."
                    )
                    await recover_active_threads_limit(guild, target_archive_count=75)
                    await asyncio.sleep(1.5)
                else:
                    logger.error("Discord 160006 active thread limit reached, but could not determine guild to auto-prune.")
                    return None
            else:
                logger.error(f"Discord HTTP error {e.status}: {e.text}")
                return None
    logger.error("Max retries reached for Discord API call.")
    return None


async def post_details_thread(
    parent: discord.Message | discord.TextChannel | discord.ForumChannel,
    thread_name: str,
    thread_text: str,
    auto_archive_duration: int = 60,
    archive_immediately: bool = True,
) -> discord.Thread | None:
    """
    Creates a thread under a message or channel, sends chunked thread_text,
    and automatically archives the thread immediately so it does not count against
    Discord's 1,000 active thread limit.
    """
    thread = None
    thread_name = sanitize_thread_name(thread_name, max_length=100)

    if isinstance(parent, discord.ForumChannel):
        thread_with_msg = await send_with_retry(
            parent.create_thread,
            name=thread_name,
            content=thread_text[:1900] if thread_text else None,
            auto_archive_duration=auto_archive_duration,
        )
        if thread_with_msg:
            thread = thread_with_msg.thread
            # If text exceeds 1900, send remaining chunks
            if len(thread_text) > 1900:
                chunks = split_message(thread_text[1900:])
                for chunk in chunks:
                    await send_with_retry(thread.send, chunk)
    elif hasattr(parent, "create_thread"):
        thread = await send_with_retry(
            parent.create_thread,
            name=thread_name,
            auto_archive_duration=auto_archive_duration,
        )
        if thread and thread_text:
            chunks = split_message(thread_text)
            for chunk in chunks:
                await send_with_retry(thread.send, chunk)

    if thread and archive_immediately:
        await archive_thread_safely(thread)

    return thread



def split_message(text: str, limit: int = 1900, **kwargs) -> list[str]:
    """
    Split a long message into chunks that fit Discord's 2000-char limit.
    Splits at newline boundaries to avoid cutting mid-sentence, and splits long unbroken lines.
    """
    if "max_length" in kwargs:
        limit = kwargs["max_length"]
    parts = []
    current = ""
    for line in text.split("\n"):
        while len(line) > limit:
            chunk = line[:limit]
            line = line[limit:]
            if current:
                parts.append(current)
                current = ""
            parts.append(chunk)

        if len(current) + len(line) + 1 > limit:
            if current:
                parts.append(current)
            current = line
        else:
            current = current + "\n" + line if current else line

    if current:
        parts.append(current)
    return parts


def parse_posted_time(raw_time: str) -> tuple[datetime | None, str, str]:
    """
    Parses a raw posted time (ISO timestamp from Upwork, or relative/date string from Guru)
    into a timezone-aware UTC datetime and Discord timestamp strings.

    Returns:
        (datetime_utc, exact_display, relative_display)
        - datetime_utc: datetime object in UTC (or None if unparseable)
        - exact_display: Discord <t:UNIX:f> (localized date + time) and UTC text
        - relative_display: Discord <t:UNIX:R> (dynamic relative time like '10 minutes ago')
    """
    if not raw_time:
        return None, "Unknown", "Unknown"

    raw = str(raw_time).strip()
    dt = None

    # 1. Try parsing numeric UNIX timestamp (Freelancer format: 1790323624)
    try:
        val = float(raw)
        if val > 100000000:  # Valid epoch
            dt = datetime.fromtimestamp(val, tz=timezone.utc)
    except (ValueError, TypeError):
        pass

    # 2. Try parsing ISO 8601 (Upwork format: 2026-09-24T18:07:56.140Z)
    if not dt:
        try:
            clean = raw.replace("Z", "+00:00")
            dt = datetime.fromisoformat(clean)
            if dt.tzinfo is None:
                dt = dt.replace(tzinfo=timezone.utc)
            else:
                dt = dt.astimezone(timezone.utc)
        except (ValueError, TypeError):
            pass

    # 2. Try parsing relative time strings (Guru format: '13 hrs ago', '25 mins ago', 'yesterday')
    if not dt:
        import re
        from datetime import timedelta
        now = datetime.now(timezone.utc)
        m = re.search(r"(\d+)\s*(sec|second|s|min|minute|m|hr|hour|h|day|d)s?\s*ago", raw, re.IGNORECASE)
        if m:
            val = int(m.group(1))
            unit = m.group(2).lower()
            if unit.startswith("s"):
                dt = now - timedelta(seconds=val)
            elif unit.startswith("m"):
                dt = now - timedelta(minutes=val)
            elif unit.startswith("h"):
                dt = now - timedelta(hours=val)
            elif unit.startswith("d"):
                dt = now - timedelta(days=val)
        elif "yesterday" in raw.lower():
            dt = now - timedelta(days=1)
        elif "just now" in raw.lower() or "recent" in raw.lower():
            dt = now
        else:
            # 3. Try parsing date format: 'on Sep 24, 2026' or 'Sep 24, 2026'
            m_date = re.search(r"(?:on\s+)?([A-Za-z]{3,}\s+\d{1,2},\s*\d{4})", raw, re.IGNORECASE)
            if m_date:
                try:
                    dt = datetime.strptime(m_date.group(1), "%b %d, %Y").replace(tzinfo=timezone.utc)
                except Exception:
                    pass

    if dt:
        epoch = int(dt.timestamp())
        exact_display = f"<t:{epoch}:f>"
        relative_display = f"<t:{epoch}:R>"
        return dt, exact_display, relative_display

    return None, raw, raw


def format_relative_time(iso_timestamp: str) -> str:
    """
    Convert an ISO 8601 timestamp to a human-readable relative time string.
    Examples: "2 minutes ago", "1 hour ago", "3 days ago"
    """
    if not iso_timestamp:
        return "Unknown"

    dt, _, rel = parse_posted_time(iso_timestamp)
    if dt:
        epoch = int(dt.timestamp())
        return f"<t:{epoch}:R>"

    return iso_timestamp


async def get_or_create_platform_channel(
    bot: discord.Client,
    platform_name: str,
    preferred_channel_id: str | int | None = None,
    save_id_callback=None,
) -> discord.TextChannel | None:
    """
    Resolves or creates a single dedicated Discord channel for a platform (e.g. 'upwork', 'guru').

    1. Tries to retrieve channel via preferred_channel_id if given.
    2. If not found or invalid, searches all bot guilds for a channel named platform_name (case-insensitive).
    3. If none exists, creates a new text channel named platform_name in the first available guild.
    4. Invokes save_id_callback(channel_id) if a channel was found/created so config can persist it.
    """
    target_name = platform_name.lower().replace(" ", "-")

    # 1. Try preferred_channel_id if specified
    if preferred_channel_id:
        try:
            cid = int(preferred_channel_id)
            channel = bot.get_channel(cid)
            if not channel:
                channel = await bot.fetch_channel(cid)
            if channel and isinstance(channel, (discord.TextChannel, discord.ForumChannel)):
                logger.info(f"📌 Using configured channel #{channel.name} ({channel.id}) for {platform_name}")
                return channel
        except Exception as e:
            logger.warning(f"Configured channel ID {preferred_channel_id} invalid or inaccessible: {e}")

    # Wait until bot guilds are populated
    await bot.wait_until_ready()

    if not bot.guilds:
        logger.error(f"Cannot resolve or create #{target_name} channel: Bot is not connected to any guild!")
        return None

    # 2. Search guilds for existing channel named target_name
    for guild in bot.guilds:
        for ch in guild.text_channels:
            if ch.name.lower() == target_name:
                logger.info(f"🎯 Found existing channel #{ch.name} ({ch.id}) in guild '{guild.name}' for {platform_name}")
                if save_id_callback:
                    try:
                        save_id_callback(str(ch.id))
                    except Exception as err:
                        logger.error(f"Error saving resolved channel_id: {err}")
                return ch

    # 3. Create channel in the first guild where bot has permission
    for guild in bot.guilds:
        try:
            new_ch = await guild.create_text_channel(
                name=target_name,
                topic=f"Real-time {platform_name.title()} freelance job alerts and discussions.",
            )
            logger.info(f"✨ Created new channel #{new_ch.name} ({new_ch.id}) in guild '{guild.name}' for {platform_name}")
            if save_id_callback:
                try:
                    save_id_callback(str(new_ch.id))
                except Exception as err:
                    logger.error(f"Error saving created channel_id: {err}")
            return new_ch
        except discord.Forbidden:
            logger.warning(f"No permission to create channel #{target_name} in guild '{guild.name}'")
        except Exception as e:
            logger.error(f"Failed to create channel #{target_name} in guild '{guild.name}': {e}")

    logger.error(f"Failed to resolve or create channel #{target_name} across all available guilds.")
    return None


def format_thread_with_proposal(thread_text: str, job: dict) -> str:
    """
    Appends Zain's Section 6 proposal starter code block to the thread text
    if not already present.
    """
    if not job:
        return thread_text

    proposal = job.get("proposal_starter")
    if not proposal:
        try:
            from utils.job_filter import generate_zain_proposal
            proposal = generate_zain_proposal(job)
            job["proposal_starter"] = proposal
        except Exception:
            proposal = ""

    if proposal and proposal not in thread_text:
        return f"{thread_text.strip()}\n\n{proposal}"
    return thread_text

