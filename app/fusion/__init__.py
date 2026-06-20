"""Evidence fusion engine.

Transforms loose, normalized findings into a single room-centric
:class:`CanonicalAreaModel`: maps observations to areas, deduplicates
overlapping evidence, attaches images and flags conflicts and missing data.
"""
from app.fusion.area_mapper import AreaMapper
from app.fusion.conflict_detector import ConflictDetector
from app.fusion.deduplicator import Deduplicator
from app.fusion.image_mapper import ImageMapper
from app.fusion.merger import EvidenceFusionEngine

__all__ = [
    "AreaMapper",
    "ConflictDetector",
    "Deduplicator",
    "ImageMapper",
    "EvidenceFusionEngine",
]
