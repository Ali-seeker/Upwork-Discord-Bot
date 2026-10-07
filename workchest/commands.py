"""
workchest/commands.py — Slash commands for managing WorkChest search trackers.
"""

import discord
from discord import app_commands
from discord.ext import commands

from logger import get_logger
from workchest.config import (
    get_tracked_queries,
    add_tracked_query,
    remove_tracked_query,
    get_channel_id
)

logger = get_logger(__name__)


class WorkChestCommands(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot

    @app_commands.command(name="workchest_list_trackers", description="List all tracked WorkChest queries.")
    async def list_trackers(self, interaction: discord.Interaction):
        queries = get_tracked_queries()
        if not queries:
            await interaction.response.send_message("No WorkChest trackers currently configured.", ephemeral=True)
            return

        embed = discord.Embed(
            title="📦 WorkChest Tracked Queries",
            description=f"Destination Channel ID: `{get_channel_id()}`",
            color=0x059669
        )
        for q in queries:
            embed.add_field(
                name=f"🏷️ {q.get('label', q.get('query'))}",
                value=f"Query: `{q.get('query')}`\nURL: {q.get('url', 'N/A')}",
                inline=False
            )
        await interaction.response.send_message(embed=embed, ephemeral=True)

    @app_commands.command(name="workchest_add_tracker", description="Add a new query to monitor on WorkChest.")
    @app_commands.describe(query="Search keyword", label="Human-readable label (optional)")
    async def add_tracker(self, interaction: discord.Interaction, query: str, label: str = ""):
        label = label.strip() or query.strip()
        success = add_tracked_query(query.strip(), label)
        if success:
            await interaction.response.send_message(f"✅ Added WorkChest tracker: **{label}** (`{query}`)", ephemeral=True)
        else:
            await interaction.response.send_message(f"⚠️ WorkChest tracker **{query}** already exists or failed to save.", ephemeral=True)

    @app_commands.command(name="workchest_delete_tracker", description="Remove a tracked query from WorkChest.")
    @app_commands.describe(query="Query keyword or label to remove")
    async def delete_tracker(self, interaction: discord.Interaction, query: str):
        success = remove_tracked_query(query.strip())
        if success:
            await interaction.response.send_message(f"🗑️ Removed WorkChest tracker: **{query}**", ephemeral=True)
        else:
            await interaction.response.send_message(f"⚠️ Tracker **{query}** not found.", ephemeral=True)
