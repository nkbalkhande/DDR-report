"""Shared constants and controlled vocabularies.

These vocabularies power deterministic (non-AI) area mapping and issue
classification. Keeping them centralised makes the system explainable and easy to
extend for new inspection report formats.
"""
from __future__ import annotations

NOT_AVAILABLE = "Not Available"
IMAGE_NOT_AVAILABLE = "Image Not Available"

# Canonical area names and the aliases/synonyms that map onto them. Matching is
# case-insensitive and substring-based (see app.fusion.area_mapper).
AREA_ALIASES: dict[str, list[str]] = {
    "Hall": ["hall", "living room", "living", "drawing room", "lobby"],
    "Bedroom": ["bedroom", "bed room", "guest bedroom", "children bedroom", "kids room"],
    "Master Bedroom": ["master bedroom", "master bed room", "mbr", "master"],
    "Kitchen": ["kitchen", "pantry", "cooking area"],
    "Common Bathroom": [
        "common bathroom",
        "common toilet",
        "common washroom",
        "bathroom",
        "toilet",
        "washroom",
        "wc",
    ],
    "Parking Area": ["parking", "parking area", "garage", "basement parking", "stilt"],
}

# Default area display order for the DDR (matches the assignment spec).
DEFAULT_AREA_ORDER: list[str] = [
    "Hall",
    "Bedroom",
    "Master Bedroom",
    "Kitchen",
    "Common Bathroom",
    "Parking Area",
]

# Keyword groups used to classify and normalize raw inspection findings.
ISSUE_KEYWORDS: dict[str, list[str]] = {
    "dampness": ["damp", "dampness", "moisture", "wet", "seepage", "water ingress"],
    "skirting_dampness": ["skirting", "skirt level", "skirting level"],
    "efflorescence": ["efflorescence", "salt deposit", "white deposit", "powder"],
    "ceiling_seepage": ["ceiling", "slab leak", "ceiling damp", "ceiling seepage"],
    "crack": ["crack", "cracks", "fissure"],
    "tile_joint": ["tile joint", "grout", "joint gap", "tile gap"],
    "plumbing": ["plumbing", "pipe", "leak", "leakage", "drain"],
    "paint_peeling": ["peel", "peeling", "flaking", "blister"],
}

# Phrases that indicate an *absence* of an issue — important for conflict
# detection against thermal anomalies.
NEGATION_PHRASES: list[str] = [
    "no leakage",
    "no leak",
    "no dampness",
    "no moisture",
    "no seepage",
    "not observed",
    "no visible",
    "no signs of",
    "dry",
]

# Thermal cues that, when present, indicate moisture / anomaly.
THERMAL_MOISTURE_CUES: list[str] = [
    "cold anomaly",
    "cold spot",
    "coldspot",
    "moisture",
    "thermal anomaly",
    "temperature differential",
]

# A coldspot/hotspot delta above this (°C) is treated as a meaningful anomaly.
THERMAL_ANOMALY_DELTA_C = 3.0
