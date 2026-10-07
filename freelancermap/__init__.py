"""
freelancermap package — Freelancermap freelance project integration.
"""

from .poller import FreelancermapPollerCog
from .commands import FreelancermapCommandsCog


async def setup_freelancermap(bot):
    """Entry point to register Freelancermap platform cogs with the Discord bot."""
    await bot.add_cog(FreelancermapPollerCog(bot))
    await bot.add_cog(FreelancermapCommandsCog(bot))
