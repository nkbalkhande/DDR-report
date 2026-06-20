"""Text classification helpers for inspection findings.

These convert free-form sentences into normalized issue keywords using the
controlled vocabularies in :mod:`app.utils.constants`. Deterministic and
explainable — the LLM is reserved for higher-level reasoning later.
"""
from __future__ import annotations

import re

from app.utils.constants import ISSUE_KEYWORDS, NEGATION_PHRASES

_SENTENCE_SPLIT_RE = re.compile(r"(?<=[.;\n])\s+")


def split_sentences(text: str) -> list[str]:
    """Split a block of text into trimmed, non-empty sentences/lines."""
    parts = _SENTENCE_SPLIT_RE.split(text)
    return [p.strip(" \t-•*") for p in parts if p.strip(" \t-•*")]


def extract_keywords(text: str) -> list[str]:
    """Return the set of issue keys whose vocabulary appears in ``text``."""
    lowered = text.casefold()
    found: list[str] = []
    for issue_key, vocab in ISSUE_KEYWORDS.items():
        if any(term in lowered for term in vocab):
            found.append(issue_key)
    return found


def classify_issue(text: str) -> str | None:
    """Return the most specific issue label found in ``text``, if any."""
    keywords = extract_keywords(text)
    if not keywords:
        return None
    # Prefer the most specific (longest key tends to be more specific here).
    priority = [
        "skirting_dampness",
        "ceiling_seepage",
        "efflorescence",
        "tile_joint",
        "crack",
        "plumbing",
        "paint_peeling",
        "dampness",
    ]
    for key in priority:
        if key in keywords:
            return key
    return keywords[0]


def is_negation(text: str) -> bool:
    """True if the text asserts the *absence* of an issue (e.g. 'no leakage')."""
    lowered = text.casefold()
    return any(phrase in lowered for phrase in NEGATION_PHRASES)
