"""
utils/scaling.py — 30+ Platform scaling, startup staggering, and cadence orchestration.

Implements the canonical scaling patterns defined in SCALING_STRATEGY.md:
1. Anti-Thundering Herd Staggering (Jitter): Staggers the initial polling boot of
   platforms by 20-second increments so 30+ platforms never slam the network,
   database, or Discord gateway simultaneously.
2. Standard Cadence Enforcement: Normalizes fetch intervals to recommended
   10–15 minute batches (600–900s) for sustainable 24/7 background operation.
3. Platform Cluster Mapping: Groups platforms into logical clusters for multi-process
   runners or PM2 execution.
"""

import asyncio
from logger import get_logger

logger = get_logger(__name__)

# Standard scaling parameters
DEFAULT_STAGGER_INTERVAL_SECONDS = 20
DEFAULT_SCALED_FETCH_INTERVAL = 600  # 10 minutes

# In-memory registry tracking startup order for active platforms in the process
_PLATFORM_REGISTRY: list[str] = []

# Predefined platform clusters for multi-terminal or PM2 scaling
PLATFORM_CLUSTERS = {
    1: ["upwork", "guru", "freelancer", "peopleperhour", "truelancer", "99freelas"],
    2: ["workana", "threads", "facebook", "zinnhub", "devoffer"],
    3: ["iworkfreelancer", "freelancexchain", "seemerce", "tasklada"],  # Allocated for platforms 12–15
    4: [],  # Allocated for future platforms 16–21
    5: [],  # Allocated for future platforms 22–30+
}


def register_platform_for_scaling(platform_name: str) -> int:
    """
    Registers a platform and returns its zero-based index in the boot sequence.
    """
    clean = platform_name.strip().lower()
    if clean not in _PLATFORM_REGISTRY:
        _PLATFORM_REGISTRY.append(clean)
    return _PLATFORM_REGISTRY.index(clean)


def get_platform_stagger_delay(platform_name: str, interval: int = DEFAULT_STAGGER_INTERVAL_SECONDS) -> int:
    """
    Calculates the startup offset delay in seconds for the given platform.
    Platform 0 -> 0s
    Platform 1 -> 20s
    Platform 2 -> 40s
    ...
    Platform N -> N * 20s
    """
    idx = register_platform_for_scaling(platform_name)
    return idx * interval


async def wait_for_platform_stagger(bot, platform_name: str, interval: int = DEFAULT_STAGGER_INTERVAL_SECONDS):
    """
    Awaits bot readiness and then applies the calculated staggering jitter delay
    before the poller's first execution cycle.
    """
    await bot.wait_until_ready()
    delay = get_platform_stagger_delay(platform_name, interval)
    plat = platform_name.upper()

    if delay > 0:
        logger.info(
            f"[{plat}] ⏳ Scaling jitter active: staggering start by {delay}s to avoid thundering herd..."
        )
        await asyncio.sleep(delay)
        logger.info(f"[{plat}] 🚀 Stagger delay elapsed ({delay}s). Starting polling loop.")
    else:
        logger.info(f"[{plat}] 🚀 Lead platform ready. Starting polling loop immediately (0s delay).")


def get_effective_fetch_interval(configured_interval: int | None, default_interval: int = DEFAULT_SCALED_FETCH_INTERVAL) -> int:
    """
    Validates and normalizes fetch_interval. If interval is missing or set to an
    unrealistically aggressive interval (< 60s), returns default scaled cadence (600s).
    """
    if configured_interval is None or configured_interval < 60:
        return default_interval
    return configured_interval


def get_platforms_for_cluster(cluster_id: int) -> list[str]:
    """
    Returns list of platforms assigned to the specified cluster ID (1-5).
    """
    return PLATFORM_CLUSTERS.get(cluster_id, [])
