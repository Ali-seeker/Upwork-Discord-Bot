"""
solidgigs/commands.py — Slash commands for managing SolidGigs search trackers.
"""

import discord
from discord import app_commands
from discord.ext import commands

from logger import get_logger
from solidgigs.config import (
    get_tracked_queries,
    add_tracked_query,
    remove_tracked_query,
    get_channel_id
)

logger = get_logger(__name__)


class SolidGigsCommands(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot

    @app_commands.command(name="solidgigs_list_trackers", description="List all tracked SolidGigs categories.")
    async def list_trackers(self, interaction: discord.Interaction):
        queries = get_tracked_queries()
        if not queries:
            await interaction.response.send_message("No SolidGigs categories currently configured.", ephemeral=True)
            return

        embed = discord.Embed(
            title="🎯 SolidGigs Tracked Categories",
            description=f"Destination Channel ID: `{get_channel_id()}`",
            color=0xFF5A5F
        )
        for q in queries:
            embed.add_field(
                name=f"🏷️ {q.get('label', q.get('query'))}",
                value=f"Query: `{q.get('query')}`\nURL: {q.get('url', 'N/A')}",
                inline=False
            )
        await interaction.response.send_message(embed=embed, ephemeral=True)

    @app_commands.command(name="solidgigs_add_tracker", description="Add a new category to monitor on SolidGigs.")
    @app_commands.describe(query="Category slug (e.g. software, copywriting, seo, web-design)", label="Human-readable label (optional)")
    async def add_tracker(self, interaction: discord.Interaction, query: str, label: str = ""):
        label = label.strip() or query.strip()
        success = add_tracked_query(query.strip(), label)
        if success:
            await interaction.response.send_message(f"✅ Added SolidGigs tracker: **{label}** (`{query}`)", ephemeral=True)
        else:
            await interaction.response.send_message(f"⚠️ SolidGigs tracker **{query}** already exists or failed to save.", ephemeral=True)

    @app_commands.command(name="solidgigs_delete_tracker", description="Remove a tracked category from SolidGigs.")
    @app_commands.describe(query="Category keyword or label to remove")
    async def delete_tracker(self, interaction: discord.Interaction, query: str):
        success = remove_tracked_query(query.strip())
        if success:
            await interaction.response.send_message(f"🗑️ Removed SolidGigs tracker: **{query}**", ephemeral=True)
        else:
            await interaction.response.send_message(f"⚠️ Tracker **{query}** not found.", ephemeral=True)
