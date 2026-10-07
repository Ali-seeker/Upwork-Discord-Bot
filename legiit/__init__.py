"""
legiit/__init__.py — Extension setup for Legiit platform.
"""

from discord.ext import commands
from legiit.poller import LegiitPoller
from legiit.commands import LegiitCommands


async def setup_legiit(bot: commands.Bot):
    """Adds Legiit poller and command cogs to the bot."""
    if not bot.get_cog("LegiitCommands"):
        await bot.add_cog(LegiitCommands(bot))
    if not bot.get_cog("LegiitPoller"):
        await bot.add_cog(LegiitPoller(bot))
