"""Robust JSON parsing of LLM responses.

LLMs occasionally wrap JSON in markdown fences or add stray prose. This module
extracts the JSON object defensively before schema validation.
"""
from __future__ import annotations

import json
import re

from app.core.exceptions import LLMError

_FENCE_RE = re.compile(r"```(?:json)?\s*(.*?)\s*```", re.DOTALL)


def parse_json_response(raw: str) -> dict:
    """Parse ``raw`` LLM text into a JSON object, tolerating fences/prose."""
    text = raw.strip()

    # 1) Direct parse.
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        pass

    # 2) Strip a markdown code fence if present.
    fence = _FENCE_RE.search(text)
    if fence:
        try:
            return json.loads(fence.group(1))
        except json.JSONDecodeError:
            pass

    # 3) Extract the outermost {...} object.
    start = text.find("{")
    end = text.rfind("}")
    if start != -1 and end != -1 and end > start:
        candidate = text[start : end + 1]
        try:
            return json.loads(candidate)
        except json.JSONDecodeError as exc:
            raise LLMError(f"Could not parse JSON from LLM response: {exc}") from exc

    raise LLMError("LLM response did not contain a JSON object.")
