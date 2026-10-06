"""
devoffer/__init__.py — Package initialization and setup helper for DevOffer.
"""

from discord.ext import commands
from devoffer.poller import DevOfferPoller
from devoffer.commands import DevOfferCommands


async def setup_devoffer(bot: commands.Bot):
    """
    Registers DevOffer cogs (Commands and Poller) with the Discord bot.
    """
    await bot.add_cog(DevOfferCommands(bot))
    await bot.add_cog(DevOfferPoller(bot))
