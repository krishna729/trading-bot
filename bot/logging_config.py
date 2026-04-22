"""
Logging configuration for the trading bot.
Sets up both file and console handlers with structured formatting.
"""

import logging
import os
from datetime import datetime


LOG_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "logs")
os.makedirs(LOG_DIR, exist_ok=True)

LOG_FILE = os.path.join(LOG_DIR, f"trading_bot_{datetime.now().strftime('%Y%m%d')}.log")


def setup_logger(name: str = "trading_bot") -> logging.Logger:
    """
    Configure and return a logger with both file and console handlers.

    File handler: DEBUG level — captures everything including raw API payloads.
    Console handler: INFO level — shows only relevant user-facing messages.
    """
    logger = logging.getLogger(name)

    if logger.handlers:
        return logger  # Already configured; avoid duplicate handlers.

    logger.setLevel(logging.DEBUG)

    fmt_verbose = logging.Formatter(
        fmt="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )
    fmt_console = logging.Formatter(
        fmt="%(levelname)-8s | %(message)s",
    )

    # --- File handler (DEBUG) ---
    fh = logging.FileHandler(LOG_FILE, encoding="utf-8")
    fh.setLevel(logging.DEBUG)
    fh.setFormatter(fmt_verbose)
    logger.addHandler(fh)

    # --- Console handler (INFO) ---
    ch = logging.StreamHandler()
    ch.setLevel(logging.INFO)
    ch.setFormatter(fmt_console)
    logger.addHandler(ch)

    return logger


def get_logger(name: str = "trading_bot") -> logging.Logger:
    """Return a child logger under the root trading_bot namespace."""
    return logging.getLogger(f"trading_bot.{name}")
