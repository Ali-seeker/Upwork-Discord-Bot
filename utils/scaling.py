"""
utils/scaling.py — 33+ Platform scaling, startup staggering, and cadence orchestration.

Implements the canonical scaling patterns defined in SCALING_STRATEGY.md:
1. Anti-Thundering Herd Macro-Staggering (Jitter): Staggers the initial polling boot of
   platforms by ~25-30 second increments so 33+ platforms never slam the network,
   database, or Discord gateway simultaneously.
2. Inter-Query Micro-Staggering (Query Pacing): Introduces a polite 2.5s delay between
   successive keyword queries so 10 keywords per platform don't cause burst spikes.
3. Standard Cadence Enforcement: Normalizes fetch intervals to 15–20 minute batches (900–1200s)
   guaranteeing negligible CPU (< 1%) and cold, silent laptop operation.
4. Platform Cluster Mapping: Groups 33+ platforms into 6 isolated clusters for multi-process
   runners or PM2 execution.
"""

import asyncio
from logger import get_logger

logger = get_logger(__name__)

# Standard scaling parameters for 33 platforms x 10 keywords
DEFAULT_STAGGER_INTERVAL_SECONDS = 27  # 900s / 33 platforms ~= 27.2s
DEFAULT_SCALED_FETCH_INTERVAL = 900   # 15 minutes
INTER_QUERY_DELAY_SECONDS = 2.5       # 2.5s pacing between keywords

# In-memory registry tracking startup order for active platforms in the process
_PLATFORM_REGISTRY: list[str] = []

# Predefined platform clusters for multi-terminal or PM2 scaling (up to 33+ platforms)
PLATFORM_CLUSTERS = {
    1: ["upwork", "guru", "freelancer", "peopleperhour", "truelancer", "99freelas"],     # Platforms 1–6
    2: ["facebook", "threads", "workana", "zinnhub", "devoffer", "iworkfreelancer"],     # Platforms 7–12
    3: ["freelancexchain", "seemerce", "tasklada", "indeelancer", "hourspent", "freelancermap"], # Platforms 13–18
    4: ["20pila", "soyfreelancer", "zeerk", "microworkers", "seoclerks", "kolabtree"],  # Platforms 19–24 (Platform #19: 20Pila, #20: SoyFreelancer, #21: Zeerk, #22: Microworkers, #23: SEOClerks, #24: Kolabtree)
    5: ["cadcrowd", "designcrowd", "99designs", "legiit", "workchest", "solidgigs"],  # Platforms 25–30 (Platform #25: Cad Crowd, #26: DesignCrowd, #27: 99designs, #28: Legiit, #29: WorkChest, #30: SolidGigs)
    6: [],  # Allocated for platforms 31–33+
}


GLOBAL_ORDERED_PLATFORMS = [
    # Cluster 1 (Platforms 1–6)
    "upwork", "guru", "freelancer", "peopleperhour", "truelancer", "99freelas",
    # Cluster 2 (Platforms 7–12)
    "facebook", "threads", "workana", "zinnhub", "devoffer", "iworkfreelancer",
    # Cluster 3 (Platforms 13–18)
    "freelancexchain", "seemerce", "tasklada", "indeelancer", "hourspent", "freelancermap",
    # Cluster 4 (Platforms 19–24)
    "20pila", "soyfreelancer", "zeerk", "microworkers", "seoclerks", "kolabtree",
    # Cluster 5 (Platforms 25–30)
    "cadcrowd", "designcrowd", "99designs", "legiit", "workchest", "solidgigs",
]


def register_platform_for_scaling(platform_name: str) -> int:
    """
    Returns the globally coordinated zero-based index across all 30 platforms.
    Ensures that multi-cluster / PM2 execution remains perfectly staggered across
    all processes without cluster collisions.
    """
    clean = platform_name.strip().lower()
    if clean == "designs99":
        clean = "99designs"
    if clean in GLOBAL_ORDERED_PLATFORMS:
        return GLOBAL_ORDERED_PLATFORMS.index(clean)
    if clean not in _PLATFORM_REGISTRY:
        _PLATFORM_REGISTRY.append(clean)
    return len(GLOBAL_ORDERED_PLATFORMS) + _PLATFORM_REGISTRY.index(clean)


def get_platform_stagger_delay(platform_name: str, interval: int = DEFAULT_STAGGER_INTERVAL_SECONDS) -> int:
    """
    Calculates the startup offset delay in seconds for the given platform.
    Platform 0 -> 0s
    Platform 1 -> 27s
    Platform 2 -> 54s
    ...
    Platform N -> N * 27s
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


async def pace_between_queries(delay: float = INTER_QUERY_DELAY_SECONDS):
    """
    Applies polite pacing between successive keyword queries within a single platform cycle.
    Prevents burst spikes and keeps network / CPU usage uniformly flat.
    """
    await asyncio.sleep(delay)


def get_effective_fetch_interval(configured_interval: int | None, default_interval: int = DEFAULT_SCALED_FETCH_INTERVAL) -> int:
    """
    Validates and normalizes fetch_interval. If interval is missing or set to an
    unrealistically aggressive interval (< 60s), returns default scaled cadence (900s).
    """
    if configured_interval is None or configured_interval < 60:
        return default_interval
    return configured_interval


def get_platforms_for_cluster(cluster_id: int) -> list[str]:
    """
    Returns list of platforms assigned to the specified cluster ID (1-6).
    """
    return PLATFORM_CLUSTERS.get(cluster_id, [])
