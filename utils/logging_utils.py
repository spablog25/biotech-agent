"""logging_utils.py

Central logging helpers for the Biotech Analytics Agent.
Keeps logging format consistent across scripts.
"""

import logging
import sys
from typing import Optional


def get_logger(name: Optional[str] = None) -> logging.Logger:
    """
    Create (or return) a logger with a standard console handler.

    Parameters
    ----------
    name : Optional[str]
        Name of the logger. Use __name__ in most modules.

    Returns
    -------
    logging.Logger
    """
    logger_name = name or "biotech_agent"
    logger = logging.getLogger(logger_name)

    if logger.handlers:
        # Already configured
        return logger

    logger.setLevel(logging.INFO)

    handler = logging.StreamHandler(sys.stdout)
    handler.setLevel(logging.INFO)

    formatter = logging.Formatter(
        fmt="%(asctime)s | %(name)s | %(levelname)s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )
    handler.setFormatter(formatter)

    logger.addHandler(handler)
    logger.propagate = False

    return logger
