"""Structured logging configuration for the CLI."""

from __future__ import annotations

import logging

_LOG_FORMAT = "%(asctime)s | %(levelname)-7s | %(name)s | %(message)s"
_DATE_FORMAT = "%Y-%m-%d %H:%M:%S"


def setup_logging(verbose: bool = False) -> None:
    """Configure root logging once; quiet down chatty third-party loggers."""
    root = logging.getLogger()
    root.setLevel(logging.DEBUG if verbose else logging.INFO)
    handler = logging.StreamHandler()
    handler.setFormatter(logging.Formatter(_LOG_FORMAT, datefmt=_DATE_FORMAT))
    root.handlers.clear()
    root.addHandler(handler)
    for noisy in ("httpx", "httpcore", "matplotlib", "urllib3"):
        logging.getLogger(noisy).setLevel(logging.WARNING)
