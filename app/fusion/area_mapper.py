"""Deterministic area resolution.

Maps free-form text (headings, captions, sentences) onto canonical area names
using the alias vocabulary in :mod:`app.utils.constants`. Longest-alias-first
matching avoids 'bedroom' shadowing 'master bedroom'.
"""
from __future__ import annotations

from app.utils.constants import AREA_ALIASES


class AreaMapper:
    """Resolve text fragments to canonical area names."""

    def __init__(self, aliases: dict[str, list[str]] | None = None) -> None:
        source = aliases or AREA_ALIASES
        # Build a flat (alias, canonical) list sorted by alias length desc so
        # that more specific names win (e.g. "master bedroom" before "bedroom").
        self._pairs: list[tuple[str, str]] = sorted(
            ((alias.casefold(), canonical) for canonical, al in source.items() for alias in al),
            key=lambda pair: len(pair[0]),
            reverse=True,
        )

    def detect(self, text: str) -> str | None:
        """Return the canonical area mentioned in ``text``, or ``None``."""
        if not text:
            return None
        lowered = text.casefold()
        for alias, canonical in self._pairs:
            if alias in lowered:
                return canonical
        return None

    def normalize(self, raw_area: str) -> str:
        """Map an arbitrary area label to canonical form, preserving unknowns."""
        return self.detect(raw_area) or raw_area.strip().title()
