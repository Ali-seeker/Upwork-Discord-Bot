"""
cadcrowd/__init__.py — Extension setup for Cad Crowd platform.
"""

from discord.ext import commands
from cadcrowd.poller import CadCrowdPoller
from cadcrowd.commands import CadCrowdCommands


async def setup_cadcrowd(bot: commands.Bot):
    """Adds Cad Crowd poller and command cogs to the bot."""
    if not bot.get_cog("CadCrowdCommands"):
        await bot.add_cog(CadCrowdCommands(bot))
    if not bot.get_cog("CadCrowdPoller"):
        await bot.add_cog(CadCrowdPoller(bot))
