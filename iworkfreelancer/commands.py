"""
iworkfreelancer/commands.py — Discord slash commands for managing iWork Freelancer search query trackers.
"""

import discord
from discord import app_commands
from discord.ext import commands

from iworkfreelancer.config import (
    TRACKED_QUERIES,
    add_new_tracker,
    remove_tracker_by_label,
)
from logger import get_logger

logger = get_logger(__name__)


class IWorkFreelancerCommands(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot

    @app_commands.command(
        name="iwork_add_tracker",
        description="Add a new search keyword or query tracker for iWork Freelancer.",
    )
    @app_commands.describe(
        query="Search keyword (e.g. 'automation', 'python', 'marketing')",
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
            logger.info(f"[IWORKFREELANCER] Tracker added: '{label}' for query '{query}'")
            await interaction.response.send_message(
                f"✅ **iWork Freelancer Tracker Added**\n"
                f"• **Label:** {label}\n"
                f"• **Query:** `{query}`\n"
                f"• All matching projects will be posted to the dedicated **#iworkfreelancer** channel.",
                ephemeral=True,
            )
        except ValueError as ve:
            await interaction.response.send_message(f"⚠️ {ve}", ephemeral=True)
        except Exception as e:
            logger.error(f"[IWORKFREELANCER] Error adding tracker: {e}")
            await interaction.response.send_message(f"❌ Failed to add tracker: {e}", ephemeral=True)

    @app_commands.command(
        name="iwork_delete_tracker",
        description="Remove an iWork Freelancer search query tracker by label.",
    )
    @app_commands.describe(label="Label of the tracker to remove")
    async def delete_tracker(
        self,
        interaction: discord.Interaction,
        label: str,
    ):
        removed = remove_tracker_by_label(label.strip())
        if removed:
            logger.info(f"[IWORKFREELANCER] Tracker removed: '{label}'")
            await interaction.response.send_message(
                f"🗑️ iWork Freelancer tracker **{label}** removed.", ephemeral=True
            )
        else:
            await interaction.response.send_message(
                f"⚠️ No iWork Freelancer tracker found with label **{label}**.", ephemeral=True
            )

    @app_commands.command(
        name="iwork_list_trackers",
        description="List all active iWork Freelancer search query trackers.",
    )
    async def list_trackers(self, interaction: discord.Interaction):
        if not TRACKED_QUERIES:
            await interaction.response.send_message(
                "ℹ️ No iWork Freelancer trackers configured.", ephemeral=True
            )
            return

        embed = discord.Embed(
            title="Active iWork Freelancer Trackers",
            description="Projects matching any of these queries post to **#iworkfreelancer**:",
            color=0x00A86B,
        )

        for q in TRACKED_QUERIES:
            embed.add_field(
                name=f"🏷️ {q.get('label', 'Unnamed')}",
                value=f"• **Query:** `{q.get('query', '')}`\n• [View Marketplace URL]({q.get('url', 'https://www.iworkfreelancer.com/jobs')})",
                inline=False,
            )

        await interaction.response.send_message(embed=embed, ephemeral=True)
