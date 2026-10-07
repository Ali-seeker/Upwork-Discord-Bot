"""
zeerk/commands.py — Discord slash commands for managing Zeerk search query trackers.
"""

import discord
from discord import app_commands
from discord.ext import commands

from zeerk.config import (
    TRACKED_QUERIES,
    add_new_tracker,
    remove_tracker_by_label,
)
from logger import get_logger

logger = get_logger(__name__)


class ZeerkCommandsCog(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot

    @app_commands.command(
        name="zeerk_add_tracker",
        description="Add a new search keyword or query tracker for Zeerk.",
    )
    @app_commands.describe(
        query="Search keyword (e.g. 'automation', 'python', 'developer', 'react')",
        label="Short descriptive label for this search query",
    )
    async def add_tracker(
        self,
        interaction: discord.Interaction,
        query: str,
        label: str,
    ):
        try:
            added = add_new_tracker(query=query.strip(), label=label.strip())
            if added:
                logger.info(f"[ZEERK] Tracker added: '{label}' for query '{query}'")
                await interaction.response.send_message(
                    f"✅ **Zeerk Tracker Added**\n"
                    f"• **Label:** {label}\n"
                    f"• **Query:** `{query}`\n"
                    f"• All matching requests will be posted to the dedicated **#zeerk** channel.",
                    ephemeral=True,
                )
            else:
                await interaction.response.send_message(
                    f"⚠️ Tracker for query `{query}` already exists.", ephemeral=True
                )
        except Exception as e:
            logger.error(f"[ZEERK] Error adding tracker: {e}")
            await interaction.response.send_message(f"❌ Failed to add tracker: {e}", ephemeral=True)

    @app_commands.command(
        name="zeerk_delete_tracker",
        description="Remove a Zeerk search query tracker by label.",
    )
    @app_commands.describe(label="Label of the tracker to remove")
    async def delete_tracker(
        self,
        interaction: discord.Interaction,
        label: str,
    ):
        try:
            removed = remove_tracker_by_label(label=label.strip())
            if removed:
                logger.info(f"[ZEERK] Tracker removed: '{label}'")
                await interaction.response.send_message(
                    f"🗑️ **Zeerk Tracker Removed**\n"
                    f"• **Label:** `{label}`\n"
                    f"• The bot will no longer poll for this search query.",
                    ephemeral=True,
                )
            else:
                await interaction.response.send_message(
                    f"⚠️ Tracker with label `{label}` not found in configuration.",
                    ephemeral=True,
                )
        except Exception as e:
            logger.error(f"[ZEERK] Error removing tracker: {e}")
            await interaction.response.send_message(f"❌ Failed to remove tracker: {e}", ephemeral=True)

    @app_commands.command(
        name="zeerk_list_trackers",
        description="List all active search query trackers for Zeerk.",
    )
    async def list_trackers(self, interaction: discord.Interaction):
        try:
            queries = TRACKED_QUERIES
            if not queries:
                await interaction.response.send_message(
                    "ℹ️ No query trackers currently configured for Zeerk.",
                    ephemeral=True,
                )
                return

            embed = discord.Embed(
                title="🔍 Zeerk Active Trackers",
                description="List of search queries monitored in **#zeerk**:",
                color=0x00A887,
            )
            for idx, q_entry in enumerate(queries, 1):
                label = q_entry.get("label", "Untitled")
                q_text = q_entry.get("query", "")
                embed.add_field(
                    name=f"{idx}. {label}",
                    value=f"**Query:** `{q_text}`",
                    inline=False,
                )
            await interaction.response.send_message(embed=embed, ephemeral=True)
        except Exception as e:
            logger.error(f"[ZEERK] Error listing trackers: {e}")
            await interaction.response.send_message(f"❌ Failed to list trackers: {e}", ephemeral=True)
