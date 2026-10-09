import logging
import os
import sys
from logging.handlers import RotatingFileHandler


class SafeRotatingFileHandler(RotatingFileHandler):
    """
    Windows-safe RotatingFileHandler that avoids crashing or flooding stderr
    with PermissionError [WinError 32] when files are locked during rollover.
    """

    def doRollover(self):
        try:
            super().doRollover()
        except (PermissionError, OSError):
            # On Windows, if file is locked by another process/handle, skip rollover this cycle
            pass


def _get_cluster_suffix() -> str:
    env_cluster = os.getenv("BOT_CLUSTER")
    if env_cluster:
        return f"_cluster_{env_cluster}"

    # Check command line args e.g. --cluster 1
    args = sys.argv
    for i, arg in enumerate(args):
        if arg == "--cluster" and i + 1 < len(args):
            return f"_cluster_{args[i + 1]}"
    return ""


def get_logger(name: str) -> logging.Logger:
    """
    Returns a configured logger with both stream and file handlers.
    Creates the logs/ directory if it doesn't exist.
    """
    logger = logging.getLogger(name)

    # If already configured, return it
    if logger.handlers:
        return logger

    logger.setLevel(logging.INFO)
    logger.propagate = False

    # Detailed formatter for file
    file_formatter = logging.Formatter("%(asctime)s [%(levelname)s] %(message)s")

    # Clean formatter for terminal
    console_formatter = logging.Formatter("%(message)s")

    # Stream Handler (Terminal -> stdout so PM2 treats as out, not error)
    stream_handler = logging.StreamHandler(sys.stdout)
    stream_handler.setFormatter(console_formatter)
    logger.addHandler(stream_handler)

    # File Handler (logs/bot_cluster_X.log or logs/bot.log)
    log_dir = os.path.join(os.path.dirname(__file__), "logs")
    os.makedirs(log_dir, exist_ok=True)

    suffix = _get_cluster_suffix()
    log_file = os.path.join(log_dir, f"bot{suffix}.log")

    # Using SafeRotatingFileHandler to prevent WinError 32 lock contention on Windows
    file_handler = SafeRotatingFileHandler(
        log_file, maxBytes=10 * 1024 * 1024, backupCount=3, encoding="utf-8"
    )
    file_handler.setFormatter(file_formatter)
    logger.addHandler(file_handler)

    return logger

