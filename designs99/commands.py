"""
designs99/commands.py — Slash commands for managing 99designs search trackers.
"""

import discord
from discord import app_commands
from discord.ext import commands

from logger import get_logger
from designs99.config import (
    get_tracked_queries,
    add_tracked_query,
    remove_tracked_query,
    get_channel_id
)

logger = get_logger(__name__)


class Designs99Commands(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot

    @app_commands.command(name="99d_list_trackers", description="List all tracked 99designs queries.")
    async def list_trackers(self, interaction: discord.Interaction):
        queries = get_tracked_queries()
        if not queries:
            await interaction.response.send_message("No 99designs trackers currently configured.", ephemeral=True)
            return

        embed = discord.Embed(
            title="🎨 99designs Tracked Queries",
            description=f"Destination Channel ID: `{get_channel_id()}`",
            color=0xFA5D43
        )
        for q in queries:
            embed.add_field(
                name=f"🏷️ {q.get('label', q.get('query'))}",
                value=f"Query: `{q.get('query')}`\nURL: {q.get('url', 'N/A')}",
                inline=False
            )
        await interaction.response.send_message(embed=embed, ephemeral=True)

    @app_commands.command(name="99d_add_tracker", description="Add a new query to monitor on 99designs.")
    @app_commands.describe(query="Search keyword", label="Human-readable label (optional)")
    async def add_tracker(self, interaction: discord.Interaction, query: str, label: str = ""):
        label = label.strip() or query.strip()
        success = add_tracked_query(query.strip(), label)
        if success:
            await interaction.response.send_message(f"✅ Added 99designs tracker: **{label}** (`{query}`)", ephemeral=True)
        else:
            await interaction.response.send_message(f"⚠️ 99designs tracker **{query}** already exists or failed to save.", ephemeral=True)

    @app_commands.command(name="99d_delete_tracker", description="Remove a tracked query from 99designs.")
    @app_commands.describe(query="Query keyword or label to remove")
    async def delete_tracker(self, interaction: discord.Interaction, query: str):
        success = remove_tracked_query(query.strip())
        if success:
            await interaction.response.send_message(f"🗑️ Removed 99designs tracker: **{query}**", ephemeral=True)
        else:
            await interaction.response.send_message(f"⚠️ Tracker **{query}** not found.", ephemeral=True)
