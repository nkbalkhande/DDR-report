"""Dependency-injection providers for the API layer.

Route handlers depend only on the :class:`DDRService`; all pipeline/storage
construction happens behind the service so it can be trivially overridden in
tests via FastAPI ``dependency_overrides``.
"""
from __future__ import annotations

from functools import lru_cache

from app.services.ddr_service import DDRService


@lru_cache(maxsize=1)
def get_ddr_service() -> DDRService:
    """Return a process-wide :class:`DDRService` instance."""
    return DDRService()
