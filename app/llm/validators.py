"""Schema validation for LLM output.

Every LLM response is validated against ``schemas/ddr.schema.json`` *and* parsed
into the :class:`DDRReport` Pydantic model before it is allowed near the renderer.
"""
from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path

from app.core.exceptions import SchemaValidationError
from app.models.ddr import DDRReport

SCHEMAS_DIR = Path(__file__).resolve().parents[2] / "schemas"


@lru_cache(maxsize=8)
def _load_schema(name: str) -> dict:
    path = SCHEMAS_DIR / name
    return json.loads(path.read_text(encoding="utf-8"))


def validate_ddr_payload(payload: dict) -> DDRReport:
    """Validate ``payload`` against the DDR JSON schema and Pydantic model.

    Raises :class:`SchemaValidationError` on any violation.
    """
    try:
        import jsonschema
    except ImportError:  # pragma: no cover - optional but recommended
        jsonschema = None  # type: ignore[assignment]

    if jsonschema is not None:
        schema = _load_schema("ddr.schema.json")
        try:
            jsonschema.validate(instance=payload, schema=schema)
        except jsonschema.ValidationError as exc:  # type: ignore[attr-defined]
            raise SchemaValidationError(
                f"DDR output failed JSON-schema validation: {exc.message}",
                details={"path": list(exc.absolute_path)},
            ) from exc

    try:
        return DDRReport.model_validate(payload)
    except Exception as exc:  # noqa: BLE001 - pydantic ValidationError
        raise SchemaValidationError(f"DDR output failed model validation: {exc}") from exc
