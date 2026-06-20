"""CLI: run the DDR pipeline on two local PDFs.

Usage::

    python scripts/run_pipeline.py path/to/inspection.pdf path/to/thermal.pdf \
        --formats html,pdf

Outputs are written under ``data/generated_reports``.
"""
from __future__ import annotations

import argparse
import asyncio
import sys
from pathlib import Path

# Ensure the project root is importable when run directly.
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.pipeline.workflow import generate_ddr  # noqa: E402
from app.services.logger import get_logger  # noqa: E402

log = get_logger("run_pipeline")


def main() -> int:
    parser = argparse.ArgumentParser(description="Generate a DDR from two PDFs.")
    parser.add_argument("inspection_pdf", type=Path, help="Path to the inspection report PDF.")
    parser.add_argument("thermal_pdf", type=Path, help="Path to the thermal report PDF.")
    parser.add_argument(
        "--formats", default="html,pdf", help="Comma-separated output formats (html,pdf,docx)."
    )
    args = parser.parse_args()

    if not args.inspection_pdf.is_file():
        log.error(f"Inspection PDF not found: {args.inspection_pdf}")
        return 1
    if not args.thermal_pdf.is_file():
        log.error(f"Thermal PDF not found: {args.thermal_pdf}")
        return 1

    formats = [f.strip() for f in args.formats.split(",") if f.strip()]
    result = asyncio.run(
        generate_ddr(
            inspection_pdf=args.inspection_pdf.read_bytes(),
            inspection_filename=args.inspection_pdf.name,
            thermal_pdf=args.thermal_pdf.read_bytes(),
            thermal_filename=args.thermal_pdf.name,
            formats=formats,
        )
    )

    log.info(f"Job {result.job_id} finished in {result.total_seconds}s")
    log.info(f"Areas: {result.area_count} | Conflicts: {result.conflict_count} "
             f"| Missing: {result.missing_count}")
    for fmt, path in result.report_paths.items():
        log.info(f"  {fmt.upper()}: {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
