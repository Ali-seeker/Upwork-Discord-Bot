"""
vintepila/commands.py — Discord slash commands for managing 20Pila / VintePila search query trackers.
"""

import discord
from discord import app_commands
from discord.ext import commands

from .config import (
    TRACKED_QUERIES,
    add_new_tracker,
    remove_tracker_by_label,
)
from logger import get_logger

logger = get_logger(__name__)


class VintePilaCommandsCog(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot

    @app_commands.command(
        name="20pila_add_tracker",
        description="Add a new search keyword or query tracker for 20Pila.",
    )
    @app_commands.describe(
        query="Search keyword (e.g. 'automation', 'video', 'design', 'ia')",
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
            logger.info(f"[20PILA] Tracker added: '{label}' for query '{query}'")
            await interaction.response.send_message(
                f"✅ **20Pila Tracker Added**\n"
                f"• **Label:** {label}\n"
                f"• **Query:** `{query}`\n"
                f"• All matching projects will be posted to the dedicated **#20pila** channel.",
                ephemeral=True,
            )
        except ValueError as ve:
            await interaction.response.send_message(f"⚠️ {ve}", ephemeral=True)
        except Exception as e:
            logger.error(f"[20PILA] Error adding tracker: {e}")
            await interaction.response.send_message(f"❌ Failed to add tracker: {e}", ephemeral=True)

    @app_commands.command(
        name="20pila_delete_tracker",
        description="Remove a 20Pila search query tracker by label.",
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
                logger.info(f"[20PILA] Tracker removed: '{label}'")
                await interaction.response.send_message(
                    f"🗑️ **20Pila Tracker Removed:** `{label}`",
                    ephemeral=True,
                )
            else:
                await interaction.response.send_message(
                    f"⚠️ Tracker with label `{label}` not found.",
                    ephemeral=True,
                )
        except Exception as e:
            logger.error(f"[20PILA] Error deleting tracker: {e}")
            await interaction.response.send_message(f"❌ Failed to remove tracker: {e}", ephemeral=True)

    @app_commands.command(
        name="20pila_list_trackers",
        description="List all active search query trackers for 20Pila.",
    )
    async def list_trackers(self, interaction: discord.Interaction):
        try:
            if not TRACKED_QUERIES:
                await interaction.response.send_message(
                    "ℹ️ No search query trackers configured for 20Pila.",
                    ephemeral=True,
                )
                return

            lines = ["📋 **Active 20Pila Trackers:**"]
            for q in TRACKED_QUERIES:
                lbl = q.get("label", "N/A")
                qry = q.get("query", "N/A")
                lines.append(f"• **{lbl}** — Query: `{qry}`")

            lines.append("\n*All matching projects post into the dedicated #20pila channel.*")
            await interaction.response.send_message("\n".join(lines), ephemeral=True)
        except Exception as e:
            logger.error(f"[20PILA] Error listing trackers: {e}")
            await interaction.response.send_message(f"❌ Failed to list trackers: {e}", ephemeral=True)
