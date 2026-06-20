"""Public configuration entrypoint.

Thin re-export so callers can ``from app.config import settings`` without caring
about the underlying cached :class:`Settings` implementation in
:mod:`app.core.settings`.
"""
from __future__ import annotations

from app.core.settings import Settings, get_settings

settings: Settings = get_settings()

__all__ = ["settings", "get_settings", "Settings"]
