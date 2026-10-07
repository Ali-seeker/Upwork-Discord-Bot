"""
freelancermap/commands.py — Discord slash commands for managing Freelancermap search query trackers.
"""

import discord
from discord import app_commands
from discord.ext import commands

from freelancermap.config import (
    TRACKED_QUERIES,
    add_new_tracker,
    remove_tracker_by_label,
)
from logger import get_logger

logger = get_logger(__name__)


class FreelancermapCommandsCog(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot

    @app_commands.command(
        name="flm_add_tracker",
        description="Add a new search keyword or query tracker for Freelancermap.",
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
            add_new_tracker(query=query.strip(), label=label.strip())
            logger.info(f"[FREELANCERMAP] Tracker added: '{label}' for query '{query}'")
            await interaction.response.send_message(
                f"✅ **Freelancermap Tracker Added**\n"
                f"• **Label:** {label}\n"
                f"• **Query:** `{query}`\n"
                f"• All matching projects will be posted to the dedicated **#freelancermap** channel.",
                ephemeral=True,
            )
        except ValueError as ve:
            await interaction.response.send_message(f"⚠️ {ve}", ephemeral=True)
        except Exception as e:
            logger.error(f"[FREELANCERMAP] Error adding tracker: {e}")
            await interaction.response.send_message(f"❌ Failed to add tracker: {e}", ephemeral=True)

    @app_commands.command(
        name="flm_delete_tracker",
        description="Remove a Freelancermap search query tracker by label.",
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
                logger.info(f"[FREELANCERMAP] Tracker removed: '{label}'")
                await interaction.response.send_message(
                    f"🗑️ **Freelancermap Tracker Removed:** `{label}`",
                    ephemeral=True,
                )
            else:
                await interaction.response.send_message(
                    f"⚠️ Tracker with label `{label}` was not found.",
                    ephemeral=True,
                )
        except Exception as e:
            logger.error(f"[FREELANCERMAP] Error deleting tracker: {e}")
            await interaction.response.send_message(f"❌ Failed to remove tracker: {e}", ephemeral=True)

    @app_commands.command(
        name="flm_list_trackers",
        description="List all currently tracked search queries for Freelancermap.",
    )
    async def list_trackers(self, interaction: discord.Interaction):
        if not TRACKED_QUERIES:
            await interaction.response.send_message(
                "ℹ️ No active Freelancermap query trackers configured.", ephemeral=True
            )
            return

        lines = ["**Active Freelancermap Query Trackers:**"]
        for q in TRACKED_QUERIES:
            query = q.get("query", "")
            label = q.get("label", query)
            lines.append(f"• **{label}**: `{query}`")

        await interaction.response.send_message("\n".join(lines), ephemeral=True)
