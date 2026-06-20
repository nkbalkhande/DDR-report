"""Centralised logging configuration built on Loguru.

A single :func:`configure_logging` call wires Loguru to the configured log level.
Modules obtain a bound logger via :func:`get_logger` so log lines carry a stage
name, aiding observability across pipeline stages.
"""
from __future__ import annotations

import sys
from typing import Any

from loguru import logger

from app.config import settings

_configured = False


def configure_logging() -> None:
    """Idempotently configure the global Loguru sink."""
    global _configured
    if _configured:
        return
    logger.remove()
    logger.add(
        sys.stderr,
        level=settings.log_level.upper(),
        backtrace=settings.debug,
        diagnose=settings.debug,
        format=(
            "<green>{time:YYYY-MM-DD HH:mm:ss.SSS}</green> | "
            "<level>{level: <8}</level> | "
            "<cyan>{extra[stage]}</cyan> | "
            "<level>{message}</level>"
        ),
    )
    _configured = True


def get_logger(stage: str = "app") -> Any:
    """Return a Loguru logger bound with a ``stage`` label."""
    configure_logging()
    return logger.bind(stage=stage)
