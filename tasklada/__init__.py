"""
tasklada package init.
"""

from tasklada.scraper import TaskLadaScraper
from tasklada.poller import TaskLadaPoller
from tasklada.commands import TaskLadaCommands


async def setup_tasklada(bot):
    """Sets up TaskLada cogs with the Discord bot."""
    await bot.add_cog(TaskLadaCommands(bot))
    await bot.add_cog(TaskLadaPoller(bot))
