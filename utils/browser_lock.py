"""
utils/browser_lock.py — Global mutex lock for headless browser automation.

Guarantees that at most ONE headless Chromium / Selenium instance runs across
all 30+ platform scrapers at any given time. This keeps system RAM usage capped
at < 1.5 GB total even under full multi-platform loads.
Supports both synchronous thread-safe context and async context managers.
"""

import threading
import asyncio
from contextlib import contextmanager, asynccontextmanager
from logger import get_logger

logger = get_logger(__name__)

# Reentrant threading lock for multi-threaded worker pools
_BROWSER_THREAD_LOCK = threading.RLock()
# Async lock for asyncio event loop coroutines
_BROWSER_ASYNC_LOCK = asyncio.Lock()


@contextmanager
def acquire_browser_lock_sync(platform: str = "unknown"):
    """
    Synchronous thread-safe context manager to acquire the browser mutex lock.
    
    Usage:
        with acquire_browser_lock_sync("upwork"):
            # Launch headless browser, refresh session, close browser
    """
    plat = platform.upper()
    logger.info(f"[{plat}] 🔒 Waiting for headless browser mutex lock...")
    with _BROWSER_THREAD_LOCK:
        logger.info(f"[{plat}] 🔑 Headless browser mutex lock acquired.")
        try:
            yield
        finally:
            logger.info(f"[{plat}] 🔓 Headless browser mutex lock released.")


@asynccontextmanager
async def acquire_browser_session(platform: str = "unknown"):
    """
    Asynchronous context manager to acquire the global browser mutex lock.

    Usage:
        async with acquire_browser_session("upwork"):
            # Launch headless browser, refresh cookies/tokens, close browser
    """
    plat = platform.upper()
    logger.info(f"[{plat}] 🔒 Waiting for headless browser mutex lock...")
    async with _BROWSER_ASYNC_LOCK:
        with _BROWSER_THREAD_LOCK:
            logger.info(f"[{plat}] 🔑 Headless browser mutex lock acquired.")
            try:
                yield
            finally:
                logger.info(f"[{plat}] 🔓 Headless browser mutex lock released.")
