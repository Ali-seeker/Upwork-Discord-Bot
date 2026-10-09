"""
main.py — Multi-platform runner for Freelance Job Discord Bots.

Run a specific platform of your choice:
  python main.py --platform upwork
  python main.py --platform guru

Or run all platforms in parallel in one process:
  python main.py --platform all
  python main.py --all

Or run different platforms in separate terminals:
  Terminal 1: python main.py --platform upwork
  Terminal 2: python main.py --platform guru
"""

import sys
import io
import os
import asyncio
import signal
import argparse
import logging
from typing import Optional
import socket
import aiohttp
from dotenv import load_dotenv

# Fix Windows console encoding
sys.stdout = io.TextIOWrapper(
    sys.stdout.buffer, encoding="utf-8", errors="replace", line_buffering=True
)
sys.stderr = io.TextIOWrapper(
    sys.stderr.buffer, encoding="utf-8", errors="replace", line_buffering=True
)

load_dotenv()

import discord
from discord.ext import commands, tasks

from logger import get_logger
from monitor import global_state, start_dashboard
from db import init_db, get_job_count, get_all_job_counts, verify_database_integrity
from utils.scaling import (
    register_platform_for_scaling,
    get_platform_stagger_delay,
    get_platforms_for_cluster,
    PLATFORM_CLUSTERS,
)
from utils.resilience import wait_for_internet_connection

logging.getLogger("discord").setLevel(logging.WARNING)
logger = get_logger("runner")

DISCORD_TOKEN = os.getenv("DISCORD_TOKEN", "")

# ---------------------------------------------------------------------------
# Platform Registry
# ---------------------------------------------------------------------------
# When you add a new platform (e.g. 'guru', 'peopleperhour'), register its
# setup function here.
AVAILABLE_PLATFORMS = {
    "upwork": {
        "name": "Upwork",
        "setup": lambda bot: _setup_upwork_platform(bot),
    },
    "guru": {
        "name": "Guru",
        "setup": lambda bot: _setup_guru_platform(bot),
    },
    "freelancer": {
        "name": "Freelancer",
        "setup": lambda bot: _setup_freelancer_platform(bot),
    },
    "peopleperhour": {
        "name": "PeoplePerHour",
        "setup": lambda bot: _setup_peopleperhour_platform(bot),
    },
    "truelancer": {
        "name": "Truelancer",
        "setup": lambda bot: _setup_truelancer_platform(bot),
    },
    "facebook": {
        "name": "Facebook",
        "setup": lambda bot: _setup_facebook_platform(bot),
    },
    "99freelas": {
        "name": "99freelas",
        "setup": lambda bot: _setup_99freelas_platform(bot),
    },
    "threads": {
        "name": "Threads",
        "setup": lambda bot: _setup_threads_platform(bot),
    },
    "workana": {
        "name": "Workana",
        "setup": lambda bot: _setup_workana_platform(bot),
    },
    "zinnhub": {
        "name": "Zinn Hub",
        "setup": lambda bot: _setup_zinnhub_platform(bot),
    },
    "devoffer": {
        "name": "DevOffer",
        "setup": lambda bot: _setup_devoffer_platform(bot),
    },
    "iworkfreelancer": {
        "name": "iWork Freelancer",
        "setup": lambda bot: _setup_iworkfreelancer_platform(bot),
    },
    "freelancexchain": {
        "name": "FreelanceXchain",
        "setup": lambda bot: _setup_freelancexchain_platform(bot),
    },
    "seemerce": {
        "name": "Seemerce",
        "setup": lambda bot: _setup_seemerce_platform(bot),
    },
    "tasklada": {
        "name": "TaskLada",
        "setup": lambda bot: _setup_tasklada_platform(bot),
    },
    "indeelancer": {
        "name": "Indeelancer",
        "setup": lambda bot: _setup_indeelancer_platform(bot),
    },
    "hourspent": {
        "name": "Hourspent",
        "setup": lambda bot: _setup_hourspent_platform(bot),
    },
    "freelancermap": {
        "name": "Freelancermap",
        "setup": lambda bot: _setup_freelancermap_platform(bot),
    },
    "20pila": {
        "name": "20Pila",
        "setup": lambda bot: _setup_20pila_platform(bot),
    },
    "soyfreelancer": {
        "name": "SoyFreelancer",
        "setup": lambda bot: _setup_soyfreelancer_platform(bot),
    },
    "zeerk": {
        "name": "Zeerk",
        "setup": lambda bot: _setup_zeerk_platform(bot),
    },
    "microworkers": {
        "name": "Microworkers",
        "setup": lambda bot: _setup_microworkers_platform(bot),
    },
    "seoclerks": {
        "name": "SEOClerks",
        "setup": lambda bot: _setup_seoclerks_platform(bot),
    },
    "kolabtree": {
        "name": "Kolabtree",
        "setup": lambda bot: _setup_kolabtree_platform(bot),
    },
    "cadcrowd": {
        "name": "Cad Crowd",
        "setup": lambda bot: _setup_cadcrowd_platform(bot),
    },
    "designcrowd": {
        "name": "DesignCrowd",
        "setup": lambda bot: _setup_designcrowd_platform(bot),
    },
    "99designs": {
        "name": "99designs",
        "setup": lambda bot: _setup_99designs_platform(bot),
    },
    "legiit": {
        "name": "Legiit",
        "setup": lambda bot: _setup_legiit_platform(bot),
    },
    "workchest": {
        "name": "WorkChest",
        "setup": lambda bot: _setup_workchest_platform(bot),
    },
    "solidgigs": {
        "name": "SolidGigs",
        "setup": lambda bot: _setup_solidgigs_platform(bot),
    },
}

PLATFORM_ALIASES = {
    "vintepila": "20pila",
    "designs99": "99designs",
}


async def _setup_upwork_platform(bot: commands.Bot):
    """Sets up Upwork platform components."""
    from upwork import setup_upwork
    await setup_upwork(bot)


async def _setup_guru_platform(bot: commands.Bot):
    """Sets up Guru platform components."""
    from guru import setup_guru
    await setup_guru(bot)


async def _setup_freelancer_platform(bot: commands.Bot):
    """Sets up Freelancer.com platform components."""
    from freelancer import setup_freelancer
    await setup_freelancer(bot)


async def _setup_peopleperhour_platform(bot: commands.Bot):
    """Sets up PeoplePerHour platform components."""
    from peopleperhour import setup_peopleperhour
    await setup_peopleperhour(bot)


async def _setup_truelancer_platform(bot: commands.Bot):
    """Sets up Truelancer platform components."""
    from truelancer import setup_truelancer
    await setup_truelancer(bot)


async def _setup_facebook_platform(bot: commands.Bot):
    """Sets up Facebook platform components."""
    from facebook import setup_facebook
    await setup_facebook(bot)


async def _setup_99freelas_platform(bot: commands.Bot):
    """Sets up 99freelas platform components."""
    import importlib
    freelas99 = importlib.import_module("99freelas")
    await freelas99.setup_99freelas(bot)


async def _setup_threads_platform(bot: commands.Bot):
    """Sets up Threads platform components."""
    from threads import setup_threads
    await setup_threads(bot)


async def _setup_workana_platform(bot: commands.Bot):
    """Sets up Workana platform components."""
    from workana import setup_workana
    await setup_workana(bot)


async def _setup_zinnhub_platform(bot: commands.Bot):
    """Sets up Zinn Hub platform components."""
    from zinnhub import setup_zinnhub
    await setup_zinnhub(bot)


async def _setup_devoffer_platform(bot: commands.Bot):
    """Sets up DevOffer platform components."""
    from devoffer import setup_devoffer
    await setup_devoffer(bot)


async def _setup_iworkfreelancer_platform(bot: commands.Bot):
    """Sets up iWork Freelancer platform components."""
    from iworkfreelancer import setup_iworkfreelancer
    await setup_iworkfreelancer(bot)


async def _setup_freelancexchain_platform(bot: commands.Bot):
    """Sets up FreelanceXchain platform components."""
    from freelancexchain import setup_freelancexchain
    await setup_freelancexchain(bot)


async def _setup_seemerce_platform(bot: commands.Bot):
    """Sets up Seemerce platform components."""
    from seemerce import setup_seemerce
    await setup_seemerce(bot)


async def _setup_tasklada_platform(bot: commands.Bot):
    """Sets up TaskLada platform components."""
    from tasklada import setup_tasklada
    await setup_tasklada(bot)


async def _setup_indeelancer_platform(bot: commands.Bot):
    """Sets up Indeelancer platform components."""
    from indeelancer import setup_indeelancer
    await setup_indeelancer(bot)


async def _setup_hourspent_platform(bot: commands.Bot):
    """Sets up Hourspent platform components."""
    from hourspent import setup_hourspent
    await setup_hourspent(bot)


async def _setup_freelancermap_platform(bot: commands.Bot):
    """Sets up Freelancermap platform components."""
    from freelancermap import setup_freelancermap
    await setup_freelancermap(bot)


async def _setup_20pila_platform(bot: commands.Bot):
    """Sets up 20Pila platform components."""
    import importlib
    pila20 = importlib.import_module("20pila")
    await pila20.setup_20pila(bot)


# Backward compatibility alias
_setup_vintepila_platform = _setup_20pila_platform


async def _setup_soyfreelancer_platform(bot: commands.Bot):
    """Sets up SoyFreelancer platform components."""
    from soyfreelancer import setup_soyfreelancer
    await setup_soyfreelancer(bot)


async def _setup_zeerk_platform(bot: commands.Bot):
    """Sets up Zeerk platform components."""
    from zeerk import setup_zeerk
    await setup_zeerk(bot)


async def _setup_microworkers_platform(bot: commands.Bot):
    """Sets up Microworkers platform components."""
    from microworkers import setup_microworkers
    await setup_microworkers(bot)


async def _setup_seoclerks_platform(bot: commands.Bot):
    """Sets up SEOClerks platform components."""
    from seoclerks import setup_seoclerks
    await setup_seoclerks(bot)


async def _setup_kolabtree_platform(bot: commands.Bot):
    """Sets up Kolabtree platform components."""
    from kolabtree import setup_kolabtree
    await setup_kolabtree(bot)


async def _setup_cadcrowd_platform(bot: commands.Bot):
    """Sets up Cad Crowd platform components."""
    from cadcrowd import setup_cadcrowd
    await setup_cadcrowd(bot)


async def _setup_designcrowd_platform(bot: commands.Bot):
    """Sets up DesignCrowd platform components."""
    from designcrowd import setup_designcrowd
    await setup_designcrowd(bot)


async def _setup_99designs_platform(bot: commands.Bot):
    """Sets up 99designs platform components."""
    from designs99 import setup_99designs
    await setup_99designs(bot)


async def _setup_legiit_platform(bot: commands.Bot):
    """Sets up Legiit platform components."""
    from legiit import setup_legiit
    await setup_legiit(bot)


async def _setup_workchest_platform(bot: commands.Bot):
    """Sets up WorkChest platform components."""
    from workchest import setup_workchest
    await setup_workchest(bot)


async def _setup_solidgigs_platform(bot: commands.Bot):
    """Sets up SolidGigs platform components."""
    from solidgigs import setup_solidgigs
    await setup_solidgigs(bot)



# ---------------------------------------------------------------------------
# Bot Factory & Runner
# ---------------------------------------------------------------------------

def create_bot(target_platforms: list[str]) -> commands.Bot:
    """Builds and configures the discord.py bot instance for selected platforms."""
    intents = discord.Intents.default()
    intents.message_content = True
    bot = commands.Bot(command_prefix="!", intents=intents)

    @bot.event
    async def setup_hook():
        # Synchronize root config.json search keyword to all platform configs
        try:
            from utils.config_sync import sync_all_platform_configs
            sync_res = sync_all_platform_configs()
            if sync_res.get("updated_platforms"):
                logger.info(f"🔄 Synced search keyword from root config.json to {len(sync_res['updated_platforms'])} platforms.")
        except Exception as e:
            logger.warning(f"⚠️ Could not sync root config.json on boot: {e}")

        # Canonicalize and deduplicate target platforms
        deduped_targets = list(dict.fromkeys(PLATFORM_ALIASES.get(p.lower(), p.lower()) for p in target_platforms))

        # Initialize database tables for all target platforms
        for p in deduped_targets:
            init_db(platform=p)
            logger.info(f"🗄️ Initialized database table for platform '{p}'")

        # Load platform components
        for p in deduped_targets:
            if p in AVAILABLE_PLATFORMS:
                setup_fn = AVAILABLE_PLATFORMS[p]["setup"]
                await setup_fn(bot)
                logger.info(f"🧩 Loaded platform engine: {AVAILABLE_PLATFORMS[p]['name']}")
            else:
                logger.warning(f"Platform '{p}' is not yet registered in AVAILABLE_PLATFORMS.")

    @tasks.loop(seconds=30)
    async def root_config_sync_watcher():
        try:
            from utils.config_sync import check_and_sync_if_modified
            if check_and_sync_if_modified():
                logger.info("🔄 [HOT-RELOAD] Detected change in root config.json! Updated all platform configs.")
        except Exception as e:
            logger.debug(f"Root config sync check error: {e}")

    @tasks.loop(minutes=20)
    async def thread_janitor_watcher():
        """
        Background maintenance loop aligning with the 20-minute scaling cycle.
        Scans guild active threads and archives older active threads if count exceeds 80,
        ensuring the server stays safely under Discord's 1,000 active thread limit.
        """
        try:
            from utils.discord_helpers import recover_active_threads_limit
            for guild in bot.guilds:
                active = list(guild.active_threads)
                if len(active) > 80:
                    logger.info(
                        f"🧹 [JANITOR] Guild '{guild.name}' has {len(active)} active threads. Auto-pruning to maintain headroom..."
                    )
                    await recover_active_threads_limit(guild, target_archive_count=len(active) - 30)
        except Exception as e:
            logger.debug(f"Thread janitor error: {e}")

    @bot.event
    async def on_ready():
        start_dashboard()
        if not root_config_sync_watcher.is_running():
            root_config_sync_watcher.start()
        if not thread_janitor_watcher.is_running():
            thread_janitor_watcher.start()
        # Immediate startup thread check
        try:
            from utils.discord_helpers import recover_active_threads_limit
            for guild in bot.guilds:
                if len(guild.active_threads) > 100:
                    logger.info(f"🧹 [JANITOR-BOOT] Guild '{guild.name}' has {len(guild.active_threads)} active threads. Running initial cleanup...")
                    await recover_active_threads_limit(guild, target_archive_count=len(guild.active_threads) - 50)
        except Exception as e:
            logger.debug(f"Startup thread janitor check skipped: {e}")
        global_state["platform"] = ",".join(target_platforms)

        # Automatically rename bot display name/nickname to "Bot" across all joined servers
        for guild in bot.guilds:
            try:
                if guild.me and guild.me.nick != "Bot":
                    await guild.me.edit(nick="Bot")
                    logger.info(f"🏷️ Updated server nickname to 'Bot' in '{guild.name}'")
            except Exception as e:
                logger.debug(f"Could not update server nickname in '{guild.name}': {e}")

        # Attempt to rename global application bot username if permitted
        try:
            if bot.user.name != "Bot":
                await bot.user.edit(username="Bot")
                logger.info("🏷️ Updated global bot username to 'Bot'")
        except Exception as e:
            logger.debug(f"Global username update skipped: {e}")
        
        counts = get_all_job_counts()
        summary_counts = " | ".join(f"{p.title()}: {cnt} jobs" for p, cnt in counts.items())
        platforms_str = ", ".join(AVAILABLE_PLATFORMS[p]["name"] for p in target_platforms if p in AVAILABLE_PLATFORMS)
        logger.info(
            f"🟢 Bot Online | 🤖 {bot.user} | 🌐 Platforms: [{platforms_str}] | 🗄️ {summary_counts or '0 jobs'} | 📊 Dash :5000"
        )

    return bot


_shutdown_count = 0
_shutdown_requested = False


def shutdown_handler(signum, frame, bot: Optional[commands.Bot] = None):
    """Handle graceful shutdown signals with force quit on double press."""
    global _shutdown_count, _shutdown_requested
    _shutdown_count += 1
    _shutdown_requested = True

    if _shutdown_count >= 2:
        logger.warning("Second shutdown signal received. Forcing immediate exit...")
        os._exit(1)

    logger.info("Received shutdown signal. Closing gracefully... (Press Ctrl+C again to force quit)")
    if bot:
        try:
            loop = asyncio.get_event_loop()
            if loop.is_running():
                loop.create_task(bot.close())
            else:
                sys.exit(0)
        except Exception:
            sys.exit(0)


async def _resilient_bot_supervisor(target_platforms: list[str]):
    """
    Supervises the Discord bot with automatic network reconnection and crash protection.
    If Wi-Fi turns off or an outage occurs, pauses and waits for network restoration,
    then automatically reconnects without crashing.
    """
    global _shutdown_requested

    while not _shutdown_requested:
        # Step 1: Ensure active internet connection before starting
        await wait_for_internet_connection(check_interval=10.0)
        if _shutdown_requested:
            break

        # Step 2: Verify database integrity on boot / recovery
        verify_database_integrity()

        bot = create_bot(target_platforms)

        # Wire shutdown handler to current bot instance
        for sig in (signal.SIGINT, signal.SIGTERM):
            try:
                signal.signal(sig, lambda s, f: shutdown_handler(s, f, bot))
            except (NotImplementedError, ValueError):
                pass

        try:
            logger.info("🔌 Connecting bot to Discord Gateway...")
            await bot.start(DISCORD_TOKEN)
        except (
            discord.errors.GatewayNotFound,
            discord.errors.ConnectionClosed,
            aiohttp.ClientConnectorError,
            aiohttp.ClientOSError,
            aiohttp.ServerDisconnectedError,
            socket.gaierror,
            ConnectionResetError,
            asyncio.TimeoutError,
            OSError,
        ) as net_err:
            if _shutdown_requested:
                break
            logger.warning(f"📡 [SUPERVISOR] Network connection lost: {net_err}")
            logger.info("   ⏳ Pausing bot operations and waiting for internet to restore...")
            try:
                if not bot.is_closed():
                    await bot.close()
            except Exception:
                pass
            await wait_for_internet_connection(check_interval=10.0)
        except Exception as e:
            if _shutdown_requested:
                break
            logger.error(f"❌ [SUPERVISOR] Unexpected error: {e}. Restarting bot in 15 seconds...", exc_info=True)
            try:
                if not bot.is_closed():
                    await bot.close()
            except Exception:
                pass
            await asyncio.sleep(15.0)
        else:
            if _shutdown_requested:
                break


def run_platform(target_platforms: list[str]):
    """Runs the Discord bot for the requested platforms with supervisor resilience."""
    if not DISCORD_TOKEN:
        logger.error("DISCORD_TOKEN is not set in your .env file.")
        logger.error("   -> Get your bot token from https://discord.com/developers/applications")
        sys.exit(1)

    # Canonicalize and deduplicate platform names
    target_platforms = list(dict.fromkeys(PLATFORM_ALIASES.get(p.lower(), p.lower()) for p in target_platforms if p))

    platforms_display = ", ".join(p.upper() for p in target_platforms)
    logger.info(f"🚀 Starting Freelance Job Bot for [{platforms_display}]...")
    for p in target_platforms:
        delay = get_platform_stagger_delay(p)
        logger.info(f"   ⏱️ Stagger schedule: [{p.upper()}] configured to start at +{delay}s")

    try:
        asyncio.run(_resilient_bot_supervisor(target_platforms))
    except (KeyboardInterrupt, SystemExit):
        logger.info("👋 Bot shutdown cleanly.")



def main():
    parser = argparse.ArgumentParser(
        description="Freelance Job Alerts Discord Bot (Multi-Platform Scaling Runner)"
    )
    parser.add_argument(
        "--platform",
        "-p",
        type=str,
        default="upwork",
        help=f"Platform(s) to run (single or comma-separated list like 'upwork,guru'), or 'all'. Default: 'upwork'",
    )
    parser.add_argument(
        "--cluster",
        "-c",
        type=int,
        choices=[1, 2, 3, 4, 5],
        help="Run platforms assigned to a specific cluster ID (e.g. 1 or 2)",
    )
    parser.add_argument(
        "--all",
        "-a",
        action="store_true",
        help="Run all available platforms in parallel in this process",
    )
    parser.add_argument(
        "--sync",
        "--sync-config",
        action="store_true",
        help="Synchronize root config.json to all platform config.json files and exit",
    )

    args = parser.parse_args()

    if args.sync:
        from utils.config_sync import sync_all_platform_configs, load_root_config
        root_data = load_root_config()
        res = sync_all_platform_configs(force=True)
        updated = res.get("updated_platforms", [])
        print(f"🔄 Synced {len(updated)} platform configs with keyword: '{root_data.get('search_keyword')}'")
        sys.exit(0)

    if args.cluster:
        cluster_platforms = get_platforms_for_cluster(args.cluster)
        platforms_to_run = list(dict.fromkeys(
            PLATFORM_ALIASES.get(p.lower(), p.lower()) for p in cluster_platforms if PLATFORM_ALIASES.get(p.lower(), p.lower()) in AVAILABLE_PLATFORMS
        ))
        if not platforms_to_run:
            logger.error(f"Cluster {args.cluster} has no available registered platforms.")
            sys.exit(1)
        logger.info(f"🧩 Running Cluster {args.cluster}: {platforms_to_run}")
    elif args.all or args.platform.lower() == "all":
        platforms_to_run = list(AVAILABLE_PLATFORMS.keys())
    elif "," in args.platform:
        parts = [p.strip().lower() for p in args.platform.split(",") if p.strip()]
        platforms_to_run = []
        for p in parts:
            p_canon = PLATFORM_ALIASES.get(p, p)
            if p_canon not in AVAILABLE_PLATFORMS:
                available_list = ", ".join(AVAILABLE_PLATFORMS.keys())
                logger.error(f"Unknown platform '{p}'. Currently available: {available_list}")
                sys.exit(1)
            if p_canon not in platforms_to_run:
                platforms_to_run.append(p_canon)
    else:
        plat = args.platform.lower().strip()
        plat_canon = PLATFORM_ALIASES.get(plat, plat)
        if plat_canon not in AVAILABLE_PLATFORMS:
            available_list = ", ".join(AVAILABLE_PLATFORMS.keys())
            logger.error(f"Unknown platform '{plat}'. Currently available: {available_list}")
            sys.exit(1)
        platforms_to_run = [plat_canon]

    run_platform(platforms_to_run)


if __name__ == "__main__":
    main()
