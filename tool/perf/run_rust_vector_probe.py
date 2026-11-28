#!/usr/bin/env python3
"""Run Rust EPACK vector core against the approved Dart EP5e snapshots."""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import statistics
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CRATE = ROOT / "tool/perf/rust_vector_probe"
DEFAULT_BINARY = CRATE / "target/release/epack_rust_probe"
PACK = ROOT / "build/espectro_perf/ep5/catalog.epack"
EXPECTED = ROOT / "build/espectro_perf/ep5e"
OUT = ROOT / "build/espectro_perf/ep6a"
TOLERANCE = 1e-12


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def json_lines(path: Path) -> list:
    with path.open(encoding="utf-8") as stream:
        return [json.loads(line) for line in stream if line.strip()]


def close_number(left, right, context: str) -> float:
    if left is None or right is None:
        if left is not None or right is not None:
            raise AssertionError(f"{context}: null mismatch {left!r} != {right!r}")
        return 0.0
    if not isinstance(left, (int, float)) or not isinstance(right, (int, float)):
        raise AssertionError(f"{context}: expected numbers {left!r}, {right!r}")
    delta = abs(float(left) - float(right))
    if not math.isclose(float(left), float(right), rel_tol=0.0, abs_tol=TOLERANCE):
        raise AssertionError(f"{context}: {left!r} != {right!r}; abs={delta}")
    return delta


def compare_vectors(expected_path: Path, actual_path: Path) -> tuple[int, float]:
    expected = json_lines(expected_path)
    actual = json_lines(actual_path)
    if len(expected) != 2906 or len(actual) != len(expected):
        raise AssertionError(f"vector line count mismatch: Dart={len(expected)} Rust={len(actual)}")
    maximum = 0.0
    for line_number, (left, right) in enumerate(zip(expected, actual), 1):
        if len(left) != 23 or len(right) != 23:
            raise AssertionError(f"vector line {line_number}: expected 23 fields")
        if left[:5] != right[:5]:
            raise AssertionError(f"vector line {line_number}: identity/category/canonical mismatch\nDart={left[:5]}\nRust={right[:5]}")
        for index in range(5, 17):
            maximum = max(maximum, close_number(left[index], right[index], f"vector line {line_number} axis {index - 5}"))
        for index in range(17, 23):
            a, b = left[index], right[index]
            if a is None or b is None:
                if a is not None or b is not None:
                    raise AssertionError(f"vector line {line_number} triad {index - 17}: null mismatch")
                continue
            if len(a) != 3 or len(b) != 3:
                raise AssertionError(f"vector line {line_number} triad {index - 17}: expected three coordinates")
            for component in range(3):
                maximum = max(maximum, close_number(a[component], b[component], f"vector line {line_number} triad {index - 17}[{component}]"))
    return len(expected), maximum


def compare_rankings(expected_path: Path, actual_path: Path) -> tuple[int, float]:
    expected = json_lines(expected_path)
    actual = json_lines(actual_path)
    if len(expected) != 19350 or len(actual) != len(expected):
        raise AssertionError(f"ranking line count mismatch: Dart={len(expected)} Rust={len(actual)}")
    maximum = 0.0
    for line_number, (left, right) in enumerate(zip(expected, actual), 1):
        if len(left) != 7 or len(right) != 7:
            raise AssertionError(f"ranking line {line_number}: expected 7 fields")
        if left[:3] != right[:3] or left[4:6] != right[4:6]:
            raise AssertionError(f"ranking order/count mismatch at line {line_number}\nDart={left}\nRust={right}")
        maximum = max(maximum, close_number(left[3], right[3], f"ranking line {line_number} similarity"))
        maximum = max(maximum, close_number(left[6], right[6], f"ranking line {line_number} coverage"))
    return len(expected), maximum


def run_once(binary: Path, run: int) -> tuple[dict, dict, dict]:
    command = [str(binary), str(PACK), str(ROOT / "assets/data"), str(OUT)]
    completed = subprocess.run(command, cwd=ROOT, text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, check=False)
    if completed.returncode:
        sys.stdout.write(completed.stdout)
        raise RuntimeError(f"Rust vector probe failed on run {run}")
    result = None
    for line in completed.stdout.splitlines():
        if line.startswith("EP6A RESULT "):
            result = json.loads(line[len("EP6A RESULT "):])
    if result is None:
        sys.stdout.write(completed.stdout)
        raise RuntimeError(f"Missing EP6A RESULT on run {run}")

    vector_path = OUT / "rust_vectors.jsonl"
    ranking_path = OUT / "rust_rankings.jsonl"
    vector_lines, vector_max = compare_vectors(EXPECTED / "pack_vectors.jsonl", vector_path)
    ranking_lines, ranking_max = compare_rankings(EXPECTED / "pack_rankings.jsonl", ranking_path)
    hashes = {"vectors": sha256(vector_path), "rankings": sha256(ranking_path)}
    match = {
        "vector_lines": vector_lines,
        "ranking_lines": ranking_lines,
        "vector_max_abs_error": vector_max,
        "ranking_max_abs_error": ranking_max,
        "ranking_order_exact": True,
    }
    print("EP6A RUN " + json.dumps({"run": run, **result, "snapshot_sha256": hashes, "match": match}, sort_keys=True), flush=True)
    return result, hashes, match


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--runs", type=int, default=5)
    parser.add_argument("--binary", type=Path, default=DEFAULT_BINARY)
    args = parser.parse_args()
    if args.runs < 2:
        parser.error("--runs must be at least 2")
    if not args.binary.is_file():
        raise FileNotFoundError(f"Rust executable not found: {args.binary}; build it with cargo first")
    if not PACK.is_file():
        raise FileNotFoundError(f"Missing {PACK}; complete EP5b first")
    for expected in (EXPECTED / "pack_vectors.jsonl", EXPECTED / "pack_rankings.jsonl"):
        if not expected.is_file():
            raise FileNotFoundError(f"Missing approved Dart snapshot: {expected}; rerun EP5e first")
    OUT.mkdir(parents=True, exist_ok=True)

    results = []
    hashes_by_run = []
    matches = []
    for run in range(1, args.runs + 1):
        result, hashes, match = run_once(args.binary, run)
        results.append(result)
        hashes_by_run.append(hashes)
        matches.append(match)
    if any(item != hashes_by_run[0] for item in hashes_by_run[1:]):
        raise AssertionError("Rust snapshots changed between independent processes")

    metrics = (
        "metadata_load_ms",
        "index_ms",
        "vector_build_ms",
        "catalog_ready_ms",
        "ranking_ms",
        "total_ms",
        "rss_before_bytes",
        "rss_after_index_bytes",
        "rss_after_vectors_bytes",
        "rss_after_ranking_bytes",
    )
    medians = {
        metric: statistics.median(row[metric] for row in results if row.get(metric) is not None)
        for metric in metrics
        if any(row.get(metric) is not None for row in results)
    }
    if medians.get("rss_before_bytes") is not None and medians.get("rss_after_vectors_bytes") is not None:
        medians["rss_vector_delta_bytes"] = statistics.median(
            row["rss_after_vectors_bytes"] - row["rss_before_bytes"]
            for row in results
            if row.get("rss_after_vectors_bytes") is not None and row.get("rss_before_bytes") is not None
        )
    if medians.get("rss_before_bytes") is not None and medians.get("rss_after_ranking_bytes") is not None:
        medians["rss_ranking_delta_bytes"] = statistics.median(
            row["rss_after_ranking_bytes"] - row["rss_before_bytes"]
            for row in results
            if row.get("rss_after_ranking_bytes") is not None and row.get("rss_before_bytes") is not None
        )

    report = {"runs": args.runs, "medians": medians, "snapshot_sha256": hashes_by_run[0], "match": matches[0], "results": results}
    report_path = OUT / "report.json"
    report_path.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print("EP6A MEDIANS " + json.dumps(medians, sort_keys=True), flush=True)
    print("EP6A MATCH " + json.dumps({"snapshot_sha256": hashes_by_run[0], "vector_lines": 2906, "ranking_lines": 19350, "numeric_tolerance": TOLERANCE, "ranking_order_exact": True}, sort_keys=True), flush=True)
    print(f"EP6A REPORT {report_path.relative_to(ROOT)}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
