#!/usr/bin/env python3
"""Run the EP6b Dart-to-Rust FFI smoke benchmark on Linux."""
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
DART_BINARY = ROOT / "build/espectro_perf/ep6b2/rust_ffi_probe"
PACK = ROOT / "build/espectro_perf/ep5/catalog.epack"
DATA_DIR = ROOT / "assets/data"
EXPECTED = ROOT / "build/espectro_perf/ep5e/pack_rankings.jsonl"
OUT = ROOT / "build/espectro_perf/ep6b2"


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--runs", type=int, default=5)
    parser.add_argument("--binary", type=Path, default=DART_BINARY)
    parser.add_argument("--library", type=Path, default=LIBRARY)
    args = parser.parse_args()
    if sys.platform != "linux":
        raise SystemExit("EP6b allocator and RSS probe currently target Linux only")
    if args.runs < 2:
        parser.error("--runs must be at least 2")
    for path in (args.binary, args.library, PACK, EXPECTED, DATA_DIR):
        if not path.exists():
            raise FileNotFoundError(path)

    OUT.mkdir(parents=True, exist_ok=True)
    results: dict[str, list[dict]] = {"json": [], "binary": []}
    for mode in ("json", "binary"):
        for run in range(1, args.runs + 1):
            completed = subprocess.run(
                [
                    str(args.binary),
                    str(args.library),
                    str(PACK),
                    str(DATA_DIR),
                    str(EXPECTED),
                    mode,
                ],
                cwd=ROOT,
                text=True,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                check=False,
            )
            if completed.returncode:
                sys.stdout.write(completed.stdout)
                raise RuntimeError(f"EP6b2 {mode} FFI probe failed on run {run}")
            result = None
            for line in completed.stdout.splitlines():
                if line.startswith("EP6B2 RESULT "):
                    result = json.loads(line[len("EP6B2 RESULT "):])
            if result is None:
                sys.stdout.write(completed.stdout)
                raise RuntimeError(f"missing EP6B2 RESULT on {mode} run {run}")
            if (
                result.get("abi_version") != 2
                or result.get("mode") != mode
                or result.get("subjects") != 2906
                or result.get("queries") != 12
                or result.get("ranking_lines") != 19350
                or result.get("ranking_order_exact") is not True
                or result.get("ranking_max_abs_error", 1.0) > 1e-12
                or result.get("lifecycle_cycles") != 3
            ):
                raise AssertionError(f"EP6b2 equivalence failed: {result}")
            results[mode].append(result)
            print(
                "EP6B2 RUN "
                + json.dumps({"mode": mode, "run": run, **result}, sort_keys=True),
                flush=True,
            )

    metrics = (
        "library_load_ms",
        "engine_open_ms",
        "key_table_ms",
        "ranking_ms",
        "lifecycle_ms",
        "rss_before_bytes",
        "rss_after_open_bytes",
        "rss_after_keys_bytes",
        "rss_after_ranking_bytes",
        "rss_after_handle_free_bytes",
        "rss_after_lifecycle_bytes",
    )
    medians = {
        mode: {
            key: statistics.median(row[key] for row in rows if row.get(key) is not None)
            for key in metrics
            if any(row.get(key) is not None for row in rows)
        }
        for mode, rows in results.items()
    }
    for mode, rows in results.items():
        for stage, key in (
            ("open", "rss_after_open_bytes"),
            ("ranking", "rss_after_ranking_bytes"),
            ("handle_free", "rss_after_handle_free_bytes"),
            ("lifecycle", "rss_after_lifecycle_bytes"),
        ):
            medians[mode][f"rss_{stage}_delta_bytes"] = statistics.median(
                row[key] - row["rss_before_bytes"]
                for row in rows
                if row.get(key) is not None and row.get("rss_before_bytes") is not None
            )
    report = {"runs_per_mode": args.runs, "medians": medians, "results": results}
    report_path = OUT / "report.json"
    report_path.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print("EP6B2 MEDIANS " + json.dumps(medians, sort_keys=True), flush=True)
    print(f"EP6B2 REPORT {report_path.relative_to(ROOT)}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
