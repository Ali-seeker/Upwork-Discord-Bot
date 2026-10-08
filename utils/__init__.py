"""
utils package — Shared utilities across all platforms.
"""

from utils.discord_helpers import (
    send_with_retry,
    split_message,
    format_relative_time,
    get_or_create_platform_channel,
    format_thread_with_proposal,
)
from utils.job_filter import is_job_eligible, generate_zain_proposal
from utils.scaling import (
    wait_for_platform_stagger,
    get_effective_fetch_interval,
    get_platform_stagger_delay,
    PLATFORM_CLUSTERS,
)
from utils.browser_lock import (
    acquire_browser_session,
    acquire_browser_lock_sync,
)
from utils.resilience import (
    is_internet_connected,
    wait_for_internet_connection,
    handle_loop_exception,
)

__all__ = [
    "send_with_retry",
    "split_message",
    "format_relative_time",
    "get_or_create_platform_channel",
    "format_thread_with_proposal",
    "is_job_eligible",
    "generate_zain_proposal",
    "wait_for_platform_stagger",
    "get_effective_fetch_interval",
    "get_platform_stagger_delay",
    "PLATFORM_CLUSTERS",
    "acquire_browser_session",
    "acquire_browser_lock_sync",
    "is_internet_connected",
    "wait_for_internet_connection",
    "handle_loop_exception",
]


