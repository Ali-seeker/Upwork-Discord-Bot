"""
soyfreelancer package — SoyFreelancer freelance project integration.
"""

from .poller import SoyFreelancerPollerCog
from .commands import SoyFreelancerCommandsCog


async def setup_soyfreelancer(bot):
    """Entry point to register SoyFreelancer platform cogs with the Discord bot."""
    if not bot.get_cog("SoyFreelancerPollerCog"):
        await bot.add_cog(SoyFreelancerPollerCog(bot))
    if not bot.get_cog("SoyFreelancerCommandsCog"):
        await bot.add_cog(SoyFreelancerCommandsCog(bot))
