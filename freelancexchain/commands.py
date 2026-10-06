"""
freelancexchain/commands.py — Discord slash commands for managing FreelanceXchain search query trackers.
"""

import discord
from discord import app_commands
from discord.ext import commands

from freelancexchain.config import (
    TRACKED_QUERIES,
    add_new_tracker,
    remove_tracker_by_label,
)
from logger import get_logger

logger = get_logger(__name__)


class FreelanceXchainCommands(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot

    @app_commands.command(
        name="fxc_add_tracker",
        description="Add a new search keyword or query tracker for FreelanceXchain.",
    )
    @app_commands.describe(
        query="Search keyword (e.g. 'automation', 'python', 'react', 'solidity')",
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
            logger.info(f"[FREELANCEXCHAIN] Tracker added: '{label}' for query '{query}'")
            await interaction.response.send_message(
                f"✅ **FreelanceXchain Tracker Added**\n"
                f"• **Label:** {label}\n"
                f"• **Query:** `{query}`\n"
                f"• All matching projects will be posted to the dedicated **#freelancexchain** channel.",
                ephemeral=True,
            )
        except ValueError as ve:
            await interaction.response.send_message(f"⚠️ {ve}", ephemeral=True)
        except Exception as e:
            logger.error(f"[FREELANCEXCHAIN] Error adding tracker: {e}")
            await interaction.response.send_message(f"❌ Failed to add tracker: {e}", ephemeral=True)

    @app_commands.command(
        name="fxc_delete_tracker",
        description="Remove a FreelanceXchain search query tracker by label.",
    )
    @app_commands.describe(label="Label of the tracker to remove")
    async def delete_tracker(
        self,
        interaction: discord.Interaction,
        label: str,
    ):
        removed = remove_tracker_by_label(label.strip())
        if removed:
            logger.info(f"[FREELANCEXCHAIN] Tracker removed: '{label}'")
            await interaction.response.send_message(
                f"🗑️ **FreelanceXchain Tracker Removed:** `{label}`",
                ephemeral=True,
            )
        else:
            await interaction.response.send_message(
                f"⚠️ No FreelanceXchain tracker found with label `{label}`.",
                ephemeral=True,
            )

    @app_commands.command(
        name="fxc_list_trackers",
        description="List all currently active FreelanceXchain search query trackers.",
    )
    async def list_trackers(self, interaction: discord.Interaction):
        if not TRACKED_QUERIES:
            await interaction.response.send_message(
                "ℹ️ No search trackers currently configured for FreelanceXchain.",
                ephemeral=True,
            )
            return

        lines = ["📋 **Active FreelanceXchain Search Trackers:**"]
        for q in TRACKED_QUERIES:
            lines.append(f"• **{q['label']}**: `{q['query']}`")

        await interaction.response.send_message("\n".join(lines), ephemeral=True)
