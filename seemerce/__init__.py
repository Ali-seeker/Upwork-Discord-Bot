"""
seemerce package init.
"""

from seemerce.scraper import SeemerceScraper
from seemerce.poller import SeemercePoller
from seemerce.commands import SeemerceCommands


async def setup_seemerce(bot):
    """Sets up Seemerce cogs with the Discord bot."""
    await bot.add_cog(SeemerceCommands(bot))
    await bot.add_cog(SeemercePoller(bot))
