"""Temperature parsing utilities for thermal reports.

Thermal PDFs report hotspot/coldspot temperatures in varied textual forms. These
regex-based parsers extract numeric °C values deterministically (no AI), so the
fusion layer can reason about temperature deltas reliably.
"""
from __future__ import annotations

import re

# Matches e.g. "Hotspot: 25.5 °C", "Hot Spot 25,5C", "max temp 25.5".
_HOTSPOT_RE = re.compile(
    r"(?:hot\s*spot|hotspot|max(?:imum)?\s*temp(?:erature)?|high)\D{0,12}?"
    r"(-?\d{1,3}(?:[.,]\d{1,2})?)",
    re.IGNORECASE,
)
_COLDSPOT_RE = re.compile(
    r"(?:cold\s*spot|coldspot|min(?:imum)?\s*temp(?:erature)?|low)\D{0,12}?"
    r"(-?\d{1,3}(?:[.,]\d{1,2})?)",
    re.IGNORECASE,
)
# Any temperature token like "23.4°C" / "23.4 C".
_TEMP_TOKEN_RE = re.compile(r"(-?\d{1,3}(?:[.,]\d{1,2})?)\s*°?\s*C\b", re.IGNORECASE)


def _to_float(raw: str | None) -> float | None:
    if raw is None:
        return None
    try:
        return float(raw.replace(",", "."))
    except ValueError:
        return None


def parse_temperatures(text: str) -> tuple[float | None, float | None]:
    """Return ``(hotspot_c, coldspot_c)`` parsed from ``text``.

    Falls back to inferring hot/cold from the min/max of any bare temperature
    tokens when explicit labels are missing.
    """
    hot = _to_float(m.group(1)) if (m := _HOTSPOT_RE.search(text)) else None
    cold = _to_float(m.group(1)) if (m := _COLDSPOT_RE.search(text)) else None

    if hot is None and cold is None:
        tokens = [
            v for raw in _TEMP_TOKEN_RE.findall(text) if (v := _to_float(raw)) is not None
        ]
        # Filter to plausible building-surface temperatures.
        tokens = [t for t in tokens if -20.0 <= t <= 80.0]
        if len(tokens) >= 2:
            hot, cold = max(tokens), min(tokens)
        elif len(tokens) == 1:
            hot = cold = tokens[0]

    return hot, cold
