"""CLI: simple timing benchmark for the DDR pipeline over a pair of PDFs."""
from __future__ import annotations

import argparse
import asyncio
import statistics
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.pipeline.workflow import generate_ddr  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(description="Benchmark the DDR pipeline.")
    parser.add_argument("inspection_pdf", type=Path)
    parser.add_argument("thermal_pdf", type=Path)
    parser.add_argument("--runs", type=int, default=3)
    args = parser.parse_args()

    inspection = args.inspection_pdf.read_bytes()
    thermal = args.thermal_pdf.read_bytes()

    durations: list[float] = []
    for i in range(args.runs):
        start = time.perf_counter()
        asyncio.run(
            generate_ddr(
                inspection_pdf=inspection,
                inspection_filename=args.inspection_pdf.name,
                thermal_pdf=thermal,
                thermal_filename=args.thermal_pdf.name,
                formats=["html"],
            )
        )
        elapsed = time.perf_counter() - start
        durations.append(elapsed)
        print(f"Run {i + 1}: {elapsed:.3f}s")

    print(f"\nmin={min(durations):.3f}s  "
          f"mean={statistics.mean(durations):.3f}s  "
          f"max={max(durations):.3f}s")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
