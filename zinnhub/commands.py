"""
zinnhub/commands.py — Discord Slash Commands for managing Zinn Hub trackers.
"""

import discord
from discord.ext import commands
from discord import app_commands
from .config import (
    TRACKED_QUERIES,
    add_new_tracker,
    remove_tracker_by_label,
    CHANNEL_NAME,
)
from logger import get_logger

logger = get_logger(__name__)


class ZinnHubCommands(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot

    @app_commands.command(
        name="zinnhub_add_tracker",
        description="Add a new search keyword for Zinn Hub (projects will post to #zinnhub)",
    )
    @app_commands.describe(
        keyword="The search term for Zinn Hub projects (e.g. 'automation', 'python', 'react')",
        label="Optional friendly display label (defaults to keyword)",
    )
    @app_commands.default_permissions(administrator=True)
    async def add_tracker(self, interaction: discord.Interaction, keyword: str, label: str | None = None):
        await interaction.response.defer(ephemeral=True)
        try:
            tracker_label = label or keyword
            add_new_tracker(keyword, tracker_label)
            msg = (
                f"✅ **Zinn Hub Tracker Added!**\n"
                f"• Keyword: `{keyword}`\n"
                f"• Label: `{tracker_label}`\n"
                f"• Destination: All matching projects will post to **#{CHANNEL_NAME}**."
            )
            await interaction.followup.send(msg)
            logger.info(f"Added new Zinn Hub tracker via slash command: {keyword} ({tracker_label})")
        except Exception as e:
            logger.error(f"Failed to add Zinn Hub tracker: {e}", exc_info=True)
            await interaction.followup.send(f"❌ Failed to add tracker: {e}")

    @app_commands.command(
        name="zinnhub_delete_tracker",
        description="Delete a search keyword from Zinn Hub tracking",
    )
    @app_commands.describe(label="The exact label/keyword of the Zinn Hub tracker to remove")
    @app_commands.default_permissions(administrator=True)
    async def delete_tracker(self, interaction: discord.Interaction, label: str):
        await interaction.response.defer(ephemeral=True)
        try:
            removed = remove_tracker_by_label(label)
            if not removed:
                await interaction.followup.send(f"❌ Could not find a Zinn Hub tracker with label `{label}`.")
                return

            await interaction.followup.send(f"🗑️ **Zinn Hub Tracker Removed!** Removed `{label}`.")
            logger.info(f"Removed Zinn Hub tracker: {label}")
        except Exception as e:
            logger.error(f"Failed to remove Zinn Hub tracker: {e}", exc_info=True)
            await interaction.followup.send(f"❌ Error removing tracker: {e}")

    @app_commands.command(
        name="zinnhub_list_trackers",
        description="List all currently active search trackers for Zinn Hub",
    )
    async def list_trackers(self, interaction: discord.Interaction):
        await interaction.response.defer(ephemeral=True)
        if not TRACKED_QUERIES:
            await interaction.followup.send("ℹ️ No active trackers configured for Zinn Hub.")
            return

        lines = [f"📋 **Active Zinn Hub Trackers ({len(TRACKED_QUERIES)}):**"]
        for idx, q in enumerate(TRACKED_QUERIES, 1):
            lbl = q.get("label", "Untitled")
            qry = q.get("query", "All")
            lines.append(f"{idx}. **{lbl}** (`query: {qry}`) ➔ `#{CHANNEL_NAME}`")

        await interaction.followup.send("\n".join(lines))
