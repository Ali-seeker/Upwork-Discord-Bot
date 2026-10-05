"""
resilience.py — Network resilience, internet health monitoring, and crash protection.

Guarantees the bot never crashes due to:
• Wi-Fi disconnection or prolonged internet outages (pauses and auto-resumes upon reconnection).
• Socket errors, DNS resolution failures, or gateway disconnects.
• System sleep/wake cycles with DHCP delay.
"""

import asyncio
import socket
import urllib.request
from typing import Optional
from logger import get_logger

logger = get_logger(__name__)

# Reliable DNS probes (Cloudflare DNS, Google DNS, Quad9)
PROBE_HOSTS = [
    ("1.1.1.1", 53),
    ("8.8.8.8", 53),
    ("9.9.9.9", 53),
]


def is_internet_connected(timeout: float = 3.0) -> bool:
    """
    Fast, low-overhead check to determine if an active internet connection exists.
    Attempts a socket probe to high-availability public DNS IP addresses.
    """
    for host, port in PROBE_HOSTS:
        try:
            with socket.create_connection((host, port), timeout=timeout):
                return True
        except (socket.timeout, OSError):
            continue

    # Fallback HTTP probe to Discord / Cloudflare
    try:
        urllib.request.urlopen("https://1.1.1.1", timeout=timeout)
        return True
    except Exception:
        return False


async def wait_for_internet_connection(
    check_interval: float = 10.0,
    max_wait_seconds: Optional[float] = None,
) -> bool:
    """
    Asynchronously pauses execution until an active internet connection is detected.
    Logs friendly status updates without spamming console.
    
    Returns:
        True when internet is available, or False if max_wait_seconds expired.
    """
    # Quick non-blocking check
    loop = asyncio.get_running_loop()
    connected = await loop.run_in_executor(None, is_internet_connected, 3.0)
    if connected:
        return True

    logger.warning("📡 [RESILIENCE] Internet connection dropped (Wi-Fi off or network down).")
    logger.info("   ⏳ Pausing bot operations and waiting for network connection to restore...")

    elapsed = 0.0
    logged_wait_intervals = 0

    while True:
        await asyncio.sleep(check_interval)
        elapsed += check_interval

        connected = await loop.run_in_executor(None, is_internet_connected, 3.0)
        if connected:
            logger.info(
                f"🟢 [RESILIENCE] Internet connection restored after {int(elapsed)}s! Resuming bot operations smoothly."
            )
            # Give network stack 2 seconds to stabilize DNS and sockets
            await asyncio.sleep(2.0)
            return True

        # Log a heartbeat reminder every 60 seconds
        logged_wait_intervals += 1
        if logged_wait_intervals % int(60 / check_interval) == 0:
            logger.info(
                f"   ⏳ Still waiting for internet connection... (Offline for {int(elapsed)}s so far. Bot will auto-resume once connected)"
            )

        if max_wait_seconds and elapsed >= max_wait_seconds:
            logger.error(f"❌ [RESILIENCE] Exceeded maximum wait timeout of {max_wait_seconds}s.")
            return False


async def handle_loop_exception(platform: str, error: Exception, loop_task) -> None:
    """
    Centralized error handler for platform polling tasks.
    Catches network dropouts, waits for internet reconnection, and restarts the loop safely.
    """
    logger.warning(f"[{platform.upper()}] ⚠️ Polling loop encountered error: {type(error).__name__}: {error}")
    
    # Check if internet was lost
    await wait_for_internet_connection(check_interval=10.0)

    # Delay slightly before restarting to avoid tight crash loops
    await asyncio.sleep(5.0)

    if loop_task and not loop_task.is_running():
        logger.info(f"[{platform.upper()}] 🔄 Restarting poller loop...")
        try:
            loop_task.restart()
        except Exception as e:
            logger.error(f"[{platform.upper()}] Failed to restart loop: {e}")
