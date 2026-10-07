"""
solidgigs/__init__.py — Extension setup for SolidGigs platform.
"""

from discord.ext import commands
from solidgigs.poller import SolidGigsPoller
from solidgigs.commands import SolidGigsCommands


async def setup_solidgigs(bot: commands.Bot):
    """Adds SolidGigs poller and command cogs to the bot."""
    if not bot.get_cog("SolidGigsCommands"):
        await bot.add_cog(SolidGigsCommands(bot))
    if not bot.get_cog("SolidGigsPoller"):
        await bot.add_cog(SolidGigsPoller(bot))
