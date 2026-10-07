"""
workchest/__init__.py — Extension setup for WorkChest platform.
"""

from discord.ext import commands
from workchest.poller import WorkChestPoller
from workchest.commands import WorkChestCommands


async def setup_workchest(bot: commands.Bot):
    """Adds WorkChest poller and command cogs to the bot."""
    if not bot.get_cog("WorkChestCommands"):
        await bot.add_cog(WorkChestCommands(bot))
    if not bot.get_cog("WorkChestPoller"):
        await bot.add_cog(WorkChestPoller(bot))
