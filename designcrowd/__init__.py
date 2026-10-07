"""
designcrowd/__init__.py — Extension setup for DesignCrowd platform.
"""

from discord.ext import commands
from designcrowd.poller import DesignCrowdPoller
from designcrowd.commands import DesignCrowdCommands


async def setup_designcrowd(bot: commands.Bot):
    """Adds DesignCrowd poller and command cogs to the bot."""
    if not bot.get_cog("DesignCrowdCommands"):
        await bot.add_cog(DesignCrowdCommands(bot))
    if not bot.get_cog("DesignCrowdPoller"):
        await bot.add_cog(DesignCrowdPoller(bot))
