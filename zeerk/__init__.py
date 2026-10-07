"""
zeerk package — Zeerk freelance buyer requests integration.
"""

from .poller import ZeerkPollerCog
from .commands import ZeerkCommandsCog


async def setup_zeerk(bot):
    """Entry point to register Zeerk platform cogs with the Discord bot."""
    if not bot.get_cog("ZeerkPollerCog"):
        await bot.add_cog(ZeerkPollerCog(bot))
    if not bot.get_cog("ZeerkCommandsCog"):
        await bot.add_cog(ZeerkCommandsCog(bot))
