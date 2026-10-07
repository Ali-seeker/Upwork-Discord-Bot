"""
kolabtree/__init__.py — Extension setup for Kolabtree platform.
"""

from discord.ext import commands
from kolabtree.poller import KolabtreePoller
from kolabtree.commands import KolabtreeCommands


async def setup_kolabtree(bot: commands.Bot):
    """Adds Kolabtree poller and command cogs to the bot."""
    if not bot.get_cog("KolabtreeCommands"):
        await bot.add_cog(KolabtreeCommands(bot))
    if not bot.get_cog("KolabtreePoller"):
        await bot.add_cog(KolabtreePoller(bot))
