"""Filesystem helpers used by the storage service and extractors."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any


def ensure_dir(path: Path) -> Path:
    """Create ``path`` (and parents) if missing and return it."""
    path.mkdir(parents=True, exist_ok=True)
    return path


def write_bytes(path: Path, data: bytes) -> Path:
    """Write binary ``data`` to ``path``, creating parent dirs."""
    ensure_dir(path.parent)
    path.write_bytes(data)
    return path


def write_text(path: Path, text: str) -> Path:
    """Write UTF-8 ``text`` to ``path``, creating parent dirs."""
    ensure_dir(path.parent)
    path.write_text(text, encoding="utf-8")
    return path


def write_json(path: Path, payload: Any, *, indent: int = 2) -> Path:
    """Serialise ``payload`` as JSON to ``path``."""
    ensure_dir(path.parent)
    path.write_text(json.dumps(payload, indent=indent, default=str), encoding="utf-8")
    return path


def read_json(path: Path) -> Any:
    """Load JSON from ``path``."""
    return json.loads(path.read_text(encoding="utf-8"))


def relative_to(path: Path, root: Path) -> str:
    """Return ``path`` relative to ``root`` as a POSIX string (best-effort)."""
    try:
        return path.relative_to(root).as_posix()
    except ValueError:
        return path.as_posix()
