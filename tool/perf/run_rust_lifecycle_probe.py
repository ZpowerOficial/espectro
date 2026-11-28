#!/usr/bin/env python3
"""Run repeated open/rank/free cycles against the Linux Rust FFI engine."""
from __future__ import annotations

import argparse
import json
import statistics
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CRATE = ROOT / "tool/perf/rust_vector_probe"
LIBRARY = CRATE / "target/release/libespectro_core.so"
DART_BINARY = ROOT / "build/espectro_perf/ep6c1/rust_lifecycle_probe"
PACK = ROOT / "build/espectro_perf/ep5/catalog.epack"
DATA_DIR = ROOT / "assets/data"
OUT = ROOT / "build/espectro_perf/ep6c1"


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--runs", type=int, default=5)
    parser.add_argument("--cycles", type=int, default=100)
    parser.add_argument("--binary", type=Path, default=DART_BINARY)
    parser.add_argument("--library", type=Path, default=LIBRARY)
    args = parser.parse_args()
    if sys.platform != "linux":
        raise SystemExit("EP6c1 currently targets Linux only")
    if args.runs < 2:
        parser.error("--runs must be at least 2")
    if args.cycles < 1 or args.cycles > 10000:
        parser.error("--cycles must be between 1 and 10000")
    for path in (args.binary, args.library, PACK, DATA_DIR):
        if not path.exists():
            raise FileNotFoundError(path)

    OUT.mkdir(parents=True, exist_ok=True)
    results: list[dict] = []
    for run in range(1, args.runs + 1):
        completed = subprocess.run(
            [str(args.binary), str(args.library), str(PACK), str(DATA_DIR), str(args.cycles)],
            cwd=ROOT,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            check=False,
        )
        if completed.returncode:
            sys.stdout.write(completed.stdout)
            raise RuntimeError(f"EP6c1 lifecycle probe failed on run {run}")
        result = None
        for line in completed.stdout.splitlines():
            if line.startswith("EP6C1 RESULT "):
                result = json.loads(line[len("EP6C1 RESULT "):])
        if result is None:
            sys.stdout.write(completed.stdout)
            raise RuntimeError(f"missing EP6C1 RESULT on run {run}")
        if (
            result.get("abi_version") != 2
            or result.get("cycles") != args.cycles
            or result.get("subjects") != 2906
            or result.get("rank_calls") != args.cycles
            or result.get("live_handles_before") != 0
            or result.get("live_handles_after") != 0
            or result.get("handles_opened_delta") != args.cycles
            or result.get("handles_freed_delta") != args.cycles
        ):
            raise AssertionError(f"EP6c1 lifecycle assertion failed: {result}")
        results.append(result)
        print("EP6C1 RUN " + json.dumps({"run": run, **result}, sort_keys=True), flush=True)

    elapsed = statistics.median(row["elapsed_ms"] for row in results)
    rss_growth = [
        row["rss_after_cycles_bytes"] - row["rss_before_bytes"]
        for row in results
        if row.get("rss_after_cycles_bytes") is not None and row.get("rss_before_bytes") is not None
    ]
    medians = {
        "elapsed_ms": elapsed,
        "rss_growth_bytes": statistics.median(rss_growth) if rss_growth else None,
        "max_rss_growth_bytes": max(rss_growth) if rss_growth else None,
        "cycles_per_process": args.cycles,
        "handles_opened_per_process": args.cycles,
        "handles_freed_per_process": args.cycles,
    }
    report = {"runs": args.runs, "cycles": args.cycles, "medians": medians, "results": results}
    report_path = OUT / "lifecycle_report.json"
    report_path.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print("EP6C1 MEDIANS " + json.dumps(medians, sort_keys=True), flush=True)
    print(f"EP6C1 REPORT {report_path.relative_to(ROOT)}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
