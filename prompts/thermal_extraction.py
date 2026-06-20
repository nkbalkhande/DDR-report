"""Thermal extraction prompt (optional LLM-assisted mode)."""

prompt = """\
You are extracting structured findings from a THERMAL imaging report.

NOTE: In this system thermal extraction is performed deterministically in code
(see app/analyzers/thermal.py and app/analyzers/temperature.py). This prompt
documents the expected schema for an optional LLM-assisted mode.

Given the raw page text, return a JSON array. Each item:
{
  "area": "<canonical area name or best guess>",
  "finding": "<concise description, e.g. cold anomaly near lower wall>",
  "hotspot_c": <number or null>,
  "coldspot_c": <number or null>,
  "page": <1-based page number>
}

RULES:
- Only report temperatures explicitly present in the text.
- Use null for any temperature that is not stated.
- If no area is identifiable, use "Unassigned".
- Return ONLY the JSON array, no commentary.
"""
