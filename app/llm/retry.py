"""Retry helper for transient LLM failures and malformed output.

Retries the wrapped callable up to ``max_retries`` times, treating both provider
errors and schema-validation failures as retryable (the latter because a fresh
sample may conform).
"""
from __future__ import annotations

from collections.abc import Awaitable, Callable
from typing import TypeVar

from app.core.exceptions import LLMError, SchemaValidationError
from app.services.logger import get_logger

log = get_logger("llm_retry")

T = TypeVar("T")


async def awith_retries(func: Callable[[], Awaitable[T]], *, max_retries: int) -> T:
    """Await ``func`` with retries on :class:`LLMError`/:class:`SchemaValidationError`.

    Both provider errors and schema-validation failures are treated as
    retryable (the latter because a fresh sample may conform).
    """
    last_exc: Exception | None = None
    attempts = max(1, max_retries)
    for attempt in range(1, attempts + 1):
        try:
            return await func()
        except (LLMError, SchemaValidationError) as exc:
            last_exc = exc
            log.warning(f"LLM attempt {attempt}/{attempts} failed: {exc}")
    assert last_exc is not None
    raise last_exc
