"""
microworkers package — Microworkers crowdsourced tasks and micro-jobs integration.
"""

from microworkers.poller import MicroworkersPollerCog
from microworkers.commands import MicroworkersCommandsCog
from logger import get_logger

logger = get_logger(__name__)


async def setup_microworkers(bot):
    """Loads the Microworkers Poller and Slash Commands cogs into the Discord bot."""
    if not bot.get_cog("MicroworkersPollerCog"):
        await bot.add_cog(MicroworkersPollerCog(bot))
    if not bot.get_cog("MicroworkersCommandsCog"):
        await bot.add_cog(MicroworkersCommandsCog(bot))
