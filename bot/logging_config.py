"""
Centralized logging configuration for the trading bot.

Every API request, response, and error is written to a rotating log file
so that a full audit trail of trading activity is preserved, independent
of whatever is printed to the terminal.
"""

import logging
import os
from logging.handlers import RotatingFileHandler

LOG_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "logs")
LOG_FILE = os.path.join(LOG_DIR, "trading_bot.log")

_LOGGER_NAME = "trading_bot"
_configured = False


def get_logger() -> logging.Logger:
    """Return the shared, pre-configured logger for the whole application.

    Safe to call multiple times; configuration only happens once.
    """
    global _configured
    logger = logging.getLogger(_LOGGER_NAME)

    if not _configured:
        os.makedirs(LOG_DIR, exist_ok=True)
        logger.setLevel(logging.DEBUG)

        formatter = logging.Formatter(
            fmt="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
            datefmt="%Y-%m-%d %H:%M:%S",
        )

        # Rotating file handler: keeps logs from growing unbounded while
        # preserving history across the two required MARKET/LIMIT runs.
        file_handler = RotatingFileHandler(
            LOG_FILE, maxBytes=2_000_000, backupCount=5, encoding="utf-8"
        )
        file_handler.setLevel(logging.DEBUG)
        file_handler.setFormatter(formatter)

        # Console handler only surfaces warnings+ to avoid cluttering the
        # nice CLI output with raw API noise (see bot/display.py for that).
        console_handler = logging.StreamHandler()
        console_handler.setLevel(logging.WARNING)
        console_handler.setFormatter(formatter)

        logger.addHandler(file_handler)
        logger.addHandler(console_handler)
        _configured = True

    return logger
