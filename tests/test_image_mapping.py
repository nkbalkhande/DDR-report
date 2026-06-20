"""Tests for area mapping and temperature parsing."""
from __future__ import annotations

from app.analyzers.temperature import parse_temperatures
from app.fusion.area_mapper import AreaMapper


def test_area_mapper_prefers_specific():
    mapper = AreaMapper()
    assert mapper.detect("Observations for the Master Bedroom wall") == "Master Bedroom"
    assert mapper.detect("Issues in the kitchen sink area") == "Kitchen"
    assert mapper.detect("nothing relevant here") is None


def test_area_mapper_normalize_unknown_preserved():
    mapper = AreaMapper()
    assert mapper.normalize("Study Room") == "Study Room"


def test_parse_temperatures_labelled():
    hot, cold = parse_temperatures("Hotspot: 25.5 C  Coldspot: 20.5 C")
    assert hot == 25.5
    assert cold == 20.5


def test_parse_temperatures_inferred_from_tokens():
    hot, cold = parse_temperatures("Readings were 19.0°C and 26.0°C across the wall.")
    assert hot == 26.0
    assert cold == 19.0


def test_parse_temperatures_none_when_absent():
    hot, cold = parse_temperatures("No numeric readings present.")
    assert hot is None and cold is None
