"""
hourspent package init.
"""

from hourspent.scraper import HourspentScraper
from hourspent.poller import HourspentPoller
from hourspent.commands import HourspentCommands


async def setup_hourspent(bot):
    """Sets up Hourspent cogs with the Discord bot."""
    await bot.add_cog(HourspentCommands(bot))
    await bot.add_cog(HourspentPoller(bot))
