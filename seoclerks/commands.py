"""
seoclerks/commands.py — Slash commands for managing SEOClerks tracked queries.
"""

import discord
from discord import app_commands
from discord.ext import commands

from seoclerks.config import (
    TRACKED_QUERIES,
    add_tracked_query,
    remove_tracked_query,
)
from logger import get_logger

logger = get_logger(__name__)


class SEOClerksCommandsCog(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot

    @app_commands.command(
        name="seoclerks_add_tracker",
        description="Add a new search keyword to monitor on SEOClerks",
    )
    @app_commands.describe(
        query="Search keyword to monitor (e.g. 'Backlinks', 'Python', 'WordPress')",
        label="Optional user-friendly label for notifications",
    )
    async def add_tracker(
        self, interaction: discord.Interaction, query: str, label: str = ""
    ):
        display_label = label.strip() or query.strip()
        success = add_tracked_query(query, display_label)

        if success:
            await interaction.response.send_message(
                f"✅ **SEOClerks:** Now tracking `{query}` (Label: `{display_label}`).",
                ephemeral=True,
            )
        else:
            await interaction.response.send_message(
                f"⚠️ **SEOClerks:** Query `{query}` is already being tracked.",
                ephemeral=True,
            )

    @app_commands.command(
        name="seoclerks_delete_tracker",
        description="Remove a search keyword from SEOClerks monitoring",
    )
    @app_commands.describe(query="The keyword to stop tracking")
    async def delete_tracker(self, interaction: discord.Interaction, query: str):
        success = remove_tracked_query(query)

        if success:
            await interaction.response.send_message(
                f"🗑️ **SEOClerks:** Stopped tracking `{query}`.",
                ephemeral=True,
            )
        else:
            await interaction.response.send_message(
                f"⚠️ **SEOClerks:** Query `{query}` was not found in active trackers.",
                ephemeral=True,
            )

    @app_commands.command(
        name="seoclerks_list_trackers",
        description="List all currently tracked keywords for SEOClerks",
    )
    async def list_trackers(self, interaction: discord.Interaction):
        queries = TRACKED_QUERIES
        if not queries:
            await interaction.response.send_message(
                "ℹ️ **SEOClerks:** No keywords are currently being tracked.",
                ephemeral=True,
            )
            return

        embed = discord.Embed(
            title="🔍 SEOClerks Tracked Keywords",
            color=0x28A745,
            description="Active keyword searches being monitored:",
        )

        for i, q in enumerate(queries, 1):
            embed.add_field(
                name=f"{i}. {q.get('label', q.get('query'))}",
                value=f"Query: `{q.get('query')}`",
                inline=False,
            )

        await interaction.response.send_message(embed=embed, ephemeral=True)
