"""
designs99/__init__.py — Extension setup for 99designs platform.
"""

from discord.ext import commands
from designs99.poller import Designs99Poller
from designs99.commands import Designs99Commands


async def setup_99designs(bot: commands.Bot):
    """Adds 99designs poller and command cogs to the bot."""
    if not bot.get_cog("Designs99Commands"):
        await bot.add_cog(Designs99Commands(bot))
    if not bot.get_cog("Designs99Poller"):
        await bot.add_cog(Designs99Poller(bot))
