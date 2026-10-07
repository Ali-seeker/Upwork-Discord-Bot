"""
indeelancer package init.
"""

from indeelancer.scraper import IndeelancerScraper
from indeelancer.poller import IndeelancerPoller
from indeelancer.commands import IndeelancerCommands


async def setup_indeelancer(bot):
    """Sets up Indeelancer cogs with the Discord bot."""
    await bot.add_cog(IndeelancerCommands(bot))
    await bot.add_cog(IndeelancerPoller(bot))
