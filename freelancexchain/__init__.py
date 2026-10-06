"""
freelancexchain package init.
"""

from freelancexchain.scraper import FreelanceXchainScraper
from freelancexchain.poller import FreelanceXchainPoller
from freelancexchain.commands import FreelanceXchainCommands


async def setup_freelancexchain(bot):
    """Sets up FreelanceXchain cogs with the Discord bot."""
    await bot.add_cog(FreelanceXchainCommands(bot))
    await bot.add_cog(FreelanceXchainPoller(bot))
