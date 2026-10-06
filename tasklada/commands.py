"""
tasklada/commands.py — Discord slash commands for managing TaskLada search query trackers.
"""

import discord
from discord import app_commands
from discord.ext import commands

from tasklada.config import (
    TRACKED_QUERIES,
    add_new_tracker,
    remove_tracker_by_label,
)
from logger import get_logger

logger = get_logger(__name__)


class TaskLadaCommands(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot

    @app_commands.command(
        name="tl_add_tracker",
        description="Add a new search keyword or query tracker for TaskLada.",
    )
    @app_commands.describe(
        query="Search keyword (e.g. 'automation', 'python', 'design', 'writer')",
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
            logger.info(f"[TASKLADA] Tracker added: '{label}' for query '{query}'")
            await interaction.response.send_message(
                f"✅ **TaskLada Tracker Added**\n"
                f"• **Label:** {label}\n"
                f"• **Query:** `{query}`\n"
                f"• All matching jobs will be posted to the dedicated **#tasklada** channel.",
                ephemeral=True,
            )
        except ValueError as ve:
            await interaction.response.send_message(f"⚠️ {ve}", ephemeral=True)
        except Exception as e:
            logger.error(f"[TASKLADA] Error adding tracker: {e}")
            await interaction.response.send_message(f"❌ Failed to add tracker: {e}", ephemeral=True)

    @app_commands.command(
        name="tl_delete_tracker",
        description="Remove a TaskLada search query tracker by label.",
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
                logger.info(f"[TASKLADA] Tracker removed: '{label}'")
                await interaction.response.send_message(
                    f"🗑️ **TaskLada Tracker Removed**\n"
                    f"• **Label:** {label}",
                    ephemeral=True,
                )
            else:
                await interaction.response.send_message(
                    f"⚠️ No tracker found with label `{label}`.",
                    ephemeral=True,
                )
        except Exception as e:
            logger.error(f"[TASKLADA] Error removing tracker: {e}")
            await interaction.response.send_message(f"❌ Failed to remove tracker: {e}", ephemeral=True)

    @app_commands.command(
        name="tl_list_trackers",
        description="List all active TaskLada query trackers.",
    )
    async def list_trackers(self, interaction: discord.Interaction):
        if not TRACKED_QUERIES:
            await interaction.response.send_message("ℹ️ No active TaskLada trackers configured.", ephemeral=True)
            return

        lines = ["📋 **Active TaskLada Trackers:**"]
        for q in TRACKED_QUERIES:
            lines.append(f"• **{q.get('label', 'Unnamed')}**: `{q.get('query', '')}`")

        await interaction.response.send_message("\n".join(lines), ephemeral=True)
