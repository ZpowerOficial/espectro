#!/usr/bin/env python3
"""Run isolated JSON vs EPACK vector-only catalog benchmarks."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import statistics
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
TEST = "test/domain/epack_vector_catalog_test.dart"
PACK = ROOT / "build/espectro_perf/ep5/catalog.epack"
OUT = ROOT / "build/espectro_perf/ep5e"
SNAPSHOTS = ("vectors", "rankings")


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def run_once(flutter: str, mode: str, run: int) -> tuple[dict, dict]:
    env = os.environ.copy()
    env["EP5E_MODE"] = mode
    command = [
        flutter,
        "test",
        "--no-pub",
        TEST,
        "--reporter",
        "expanded",
    ]
    completed = subprocess.run(
        command,
        cwd=ROOT,
        env=env,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        check=False,
    )
    if completed.returncode:
        sys.stdout.write(completed.stdout)
        raise RuntimeError(f"Flutter test failed: mode={mode} run={run}")

    result = None
    for line in completed.stdout.splitlines():
        marker = "EP5E RESULT "
        if marker in line:
            result = json.loads(line.split(marker, 1)[1])
    if result is None:
        sys.stdout.write(completed.stdout)
        raise RuntimeError(f"Missing EP5E RESULT: mode={mode} run={run}")

    hashes = {}
    for name in SNAPSHOTS:
        path = OUT / f"{mode}_{name}.jsonl"
        if not path.is_file():
            raise RuntimeError(f"Missing snapshot: {path}")
        hashes[name] = sha256(path)
    print(
        "EP5E RUN "
        + json.dumps(
            {"mode": mode, "run": run, **result, "snapshot_sha256": hashes},
            sort_keys=True,
        ),
        flush=True,
    )
    return result, hashes


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--runs", type=int, default=5)
    parser.add_argument("--flutter", default="flutter")
    args = parser.parse_args()
    if args.runs < 2:
        parser.error("--runs must be at least 2")
    if not PACK.is_file():
        raise FileNotFoundError(
            f"Missing {PACK}; run the EP5a/EP5b catalog pack builder first"
        )
    OUT.mkdir(parents=True, exist_ok=True)

    results: dict[str, list[dict]] = {"json": [], "pack": []}
    hashes_by_mode: dict[str, list[dict]] = {"json": [], "pack": []}
    for run in range(1, args.runs + 1):
        for mode in ("json", "pack"):
            result, hashes = run_once(args.flutter, mode, run)
            results[mode].append(result)
            hashes_by_mode[mode].append(hashes)

    for mode in ("json", "pack"):
        first = hashes_by_mode[mode][0]
        if any(item != first for item in hashes_by_mode[mode][1:]):
            raise AssertionError(f"Non-deterministic {mode} snapshots across runs")
    if hashes_by_mode["json"][0] != hashes_by_mode["pack"][0]:
        raise AssertionError(
            "JSON and EPACK snapshots differ: "
            + json.dumps(
                {
                    "json": hashes_by_mode["json"][0],
                    "pack": hashes_by_mode["pack"][0],
                },
                sort_keys=True,
            )
        )

    metrics = (
        "load_ms",
        "index_ms",
        "catalog_ms",
        "vector_build_ms",
        "ranking_ms",
        "rss_before_bytes",
        "rss_after_load_bytes",
        "rss_after_index_bytes",
        "rss_after_catalog_bytes",
        "rss_after_ranking_bytes",
    )
    medians = {
        mode: {
            metric: statistics.median(row[metric] for row in rows)
            for metric in metrics
        }
        for mode, rows in results.items()
    }
    for mode in ("json", "pack"):
        medians[mode]["catalog_ready_ms"] = sum(
            medians[mode][metric]
            for metric in ("load_ms", "index_ms", "catalog_ms", "vector_build_ms")
        )
    report = {
        "runs": args.runs,
        "medians": medians,
        "snapshot_sha256": hashes_by_mode["json"][0],
        "snapshot_lines": {
            name: sum(1 for _ in (OUT / f"json_{name}.jsonl").open())
            for name in SNAPSHOTS
        },
        "results": results,
    }
    report_path = OUT / "report.json"
    report_path.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n")
    print("EP5E MEDIANS " + json.dumps(medians, sort_keys=True), flush=True)
    print(
        "EP5E MATCH "
        + json.dumps(
            {
                "snapshot_sha256": hashes_by_mode["json"][0],
                "snapshot_lines": report["snapshot_lines"],
            },
            sort_keys=True,
        ),
        flush=True,
    )
    print(f"EP5E REPORT {report_path.relative_to(ROOT)}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
