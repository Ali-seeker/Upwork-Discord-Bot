"""
seoclerks package — SEOClerks marketplace freelance project integration.
"""

from seoclerks.poller import SEOClerksPollerCog
from seoclerks.commands import SEOClerksCommandsCog


async def setup_seoclerks(bot):
    """Loads the SEOClerks Poller and Slash Commands cogs into the Discord bot."""
    if not bot.get_cog("SEOClerksPollerCog"):
        await bot.add_cog(SEOClerksPollerCog(bot))
    if not bot.get_cog("SEOClerksCommandsCog"):
        await bot.add_cog(SEOClerksCommandsCog(bot))
