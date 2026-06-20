"""CLI: validate a DDR JSON file against the DDR schema + Pydantic model."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.llm.validators import validate_ddr_payload  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate a DDR JSON output file.")
    parser.add_argument("ddr_json", type=Path, help="Path to a DDR JSON file.")
    args = parser.parse_args()

    if not args.ddr_json.is_file():
        print(f"File not found: {args.ddr_json}", file=sys.stderr)
        return 1

    payload = json.loads(args.ddr_json.read_text(encoding="utf-8"))
    try:
        report = validate_ddr_payload(payload)
    except Exception as exc:  # noqa: BLE001
        print(f"INVALID: {exc}", file=sys.stderr)
        return 2

    print(f"VALID: {len(report.area_observations)} area observation(s).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
