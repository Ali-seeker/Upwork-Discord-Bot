"""
zinnhub package — Zinn Hub freelance project scraping and Discord alerts.
"""

from .config import (
    TRACKED_QUERIES,
    CHANNEL_NAME,
    CHANNEL_ID,
    POLL_INTERVAL_SECONDS,
)
from .scraper import ZinnHubScraper
from .poller import ZinnHubPoller
from .formatter import format_zinnhub_job_message, format_zinnhub_thread_details


async def setup_zinnhub(bot, scraper: ZinnHubScraper = None):
    """Convenience helper to register Zinn Hub poller cog and commands cog onto a Discord bot."""
    from .commands import ZinnHubCommands
    from .poller import ZinnHubPoller

    scraper_instance = scraper or ZinnHubScraper()

    await bot.add_cog(ZinnHubCommands(bot))
    await bot.add_cog(ZinnHubPoller(bot, scraper_instance))


__all__ = [
    "ZinnHubScraper",
    "ZinnHubPoller",
    "format_zinnhub_job_message",
    "format_zinnhub_thread_details",
    "setup_zinnhub",
    "TRACKED_QUERIES",
    "CHANNEL_NAME",
    "CHANNEL_ID",
    "POLL_INTERVAL_SECONDS",
]
