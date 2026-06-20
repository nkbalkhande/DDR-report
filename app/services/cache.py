"""A minimal content-addressed cache for expensive stage outputs.

Keyed by a deterministic hash of the input, this lets re-runs of identical PDFs
skip re-extraction / re-reasoning. The default implementation is an in-process
dict; swap for Redis in production by preserving the interface.
"""
from __future__ import annotations

from typing import Any


class InMemoryCache:
    """Process-local cache. Not shared across workers."""

    def __init__(self) -> None:
        self._store: dict[str, Any] = {}

    def get(self, key: str) -> Any | None:
        return self._store.get(key)

    def set(self, key: str, value: Any) -> None:
        self._store[key] = value

    def has(self, key: str) -> bool:
        return key in self._store

    def clear(self) -> None:
        self._store.clear()


_cache = InMemoryCache()


def get_cache() -> InMemoryCache:
    return _cache
