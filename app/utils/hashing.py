"""Deterministic hashing helpers for stable ids and deduplication."""
from __future__ import annotations

import hashlib
import re


def sha1_bytes(data: bytes) -> str:
    """Return a short, stable SHA-1 hex digest for binary content."""
    return hashlib.sha1(data).hexdigest()[:16]


def sha1_text(text: str) -> str:
    """Return a short, stable SHA-1 hex digest for a text string."""
    return hashlib.sha1(text.encode("utf-8")).hexdigest()[:16]


_WS_RE = re.compile(r"\s+")
_NON_ALNUM_RE = re.compile(r"[^a-z0-9 ]+")


def normalize_text(text: str) -> str:
    """Lower-case, strip punctuation and collapse whitespace.

    Used as a canonical form for near-duplicate detection of findings.
    """
    text = text.casefold()
    text = _NON_ALNUM_RE.sub(" ", text)
    text = _WS_RE.sub(" ", text)
    return text.strip()


def finding_fingerprint(area: str, issue: str) -> str:
    """Stable fingerprint for an (area, issue) pair, for deduplication."""
    return sha1_text(f"{normalize_text(area)}|{normalize_text(issue)}")
