"""
20pila package — 20Pila freelance project integration.
"""

from .poller import VintePilaPollerCog
from .commands import VintePilaCommandsCog


async def setup_20pila(bot):
    """Entry point to register 20Pila platform cogs with the Discord bot."""
    if not bot.get_cog("VintePilaPollerCog"):
        await bot.add_cog(VintePilaPollerCog(bot))
    if not bot.get_cog("VintePilaCommandsCog"):
        await bot.add_cog(VintePilaCommandsCog(bot))


# Backward compatibility alias
setup_vintepila = setup_20pila
