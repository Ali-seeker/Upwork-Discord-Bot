"""
indeelancer/commands.py — Discord slash commands for managing Indeelancer search query trackers.
"""

import discord
from discord import app_commands
from discord.ext import commands

from indeelancer.config import (
    TRACKED_QUERIES,
    add_new_tracker,
    remove_tracker_by_label,
)
from logger import get_logger

logger = get_logger(__name__)


class IndeelancerCommands(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot

    @app_commands.command(
        name="il_add_tracker",
        description="Add a new search keyword or query tracker for Indeelancer.",
    )
    @app_commands.describe(
        query="Search keyword (e.g. 'automation', 'python', 'react', 'fastapi')",
        label="Short descriptive label for this search query",
    )
    async def add_tracker(
        self,
        interaction: discord.Interaction,
        query: str,
        label: str,
    ):
        try:
            add_new_tracker(query=query.strip(), label=label.strip())
            logger.info(f"[INDEELANCER] Tracker added: '{label}' for query '{query}'")
            await interaction.response.send_message(
                f"✅ **Indeelancer Tracker Added**\n"
                f"• **Label:** {label}\n"
                f"• **Query:** `{query}`\n"
                f"• All matching briefs will be posted to the dedicated **#indeelancer** channel.",
                ephemeral=True,
            )
        except ValueError as ve:
            await interaction.response.send_message(f"⚠️ {ve}", ephemeral=True)
        except Exception as e:
            logger.error(f"[INDEELANCER] Error adding tracker: {e}")
            await interaction.response.send_message(f"❌ Failed to add tracker: {e}", ephemeral=True)

    @app_commands.command(
        name="il_delete_tracker",
        description="Remove an Indeelancer search query tracker by label.",
    )
    @app_commands.describe(label="Label of the tracker to remove")
    async def delete_tracker(
        self,
        interaction: discord.Interaction,
        label: str,
    ):
        try:
            removed = remove_tracker_by_label(label.strip())
            if removed:
                logger.info(f"[INDEELANCER] Tracker removed: '{label}'")
                await interaction.response.send_message(
                    f"🗑️ **Indeelancer Tracker Removed**\n"
                    f"• **Label:** {label}",
                    ephemeral=True,
                )
            else:
                await interaction.response.send_message(
                    f"⚠️ No tracker found with label `{label}`.",
                    ephemeral=True,
                )
        except Exception as e:
            logger.error(f"[INDEELANCER] Error removing tracker: {e}")
            await interaction.response.send_message(f"❌ Failed to remove tracker: {e}", ephemeral=True)

    @app_commands.command(
        name="il_list_trackers",
        description="List all active Indeelancer query trackers.",
    )
    async def list_trackers(self, interaction: discord.Interaction):
        if not TRACKED_QUERIES:
            await interaction.response.send_message("ℹ️ No active Indeelancer trackers configured.", ephemeral=True)
            return

        lines = ["📋 **Active Indeelancer Trackers:**"]
        for q in TRACKED_QUERIES:
            lines.append(f"• **{q.get('label', 'Unnamed')}**: `{q.get('query', '')}`")

        await interaction.response.send_message("\n".join(lines), ephemeral=True)
