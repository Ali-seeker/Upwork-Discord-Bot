"""
iworkfreelancer/__init__.py — Package initialization and setup helper for iWork Freelancer.
"""

from discord.ext import commands
from iworkfreelancer.poller import IWorkFreelancerPoller
from iworkfreelancer.commands import IWorkFreelancerCommands


async def setup_iworkfreelancer(bot: commands.Bot):
    """
    Registers iWork Freelancer cogs (Commands and Poller) with the Discord bot.
    """
    await bot.add_cog(IWorkFreelancerCommands(bot))
    await bot.add_cog(IWorkFreelancerPoller(bot))
