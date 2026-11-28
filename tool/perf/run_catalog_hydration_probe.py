#!/usr/bin/env python3
"""EP5d: compare real AppData JSON loading with EPACK model hydration."""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import re
import statistics
import subprocess
import sys

RESULT_RE = re.compile(r"EP5D RESULT (\{.*\})")
METRICS = (
    "load_ms",
    "study_catalog_ms",
    "ranking_snapshot_ms",
    "rss_before_bytes",
    "rss_after_load_bytes",
    "rss_after_catalog_bytes",
    "rss_after_ranking_bytes",
)


def emit(label: str, value: object) -> None:
    print(f"EP5D {label} {json.dumps(value, sort_keys=True)}", flush=True)


def run_mode(mode: str) -> dict[str, object]:
    env = os.environ.copy()
    env["EP5D_MODE"] = mode
    command = [
        "flutter",
        "test",
        "--no-pub",
        "test/data/epack_app_data_test.dart",
        "--reporter",
        "expanded",
    ]
    completed = subprocess.run(
        command,
        env=env,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        check=False,
    )
    print(completed.stdout, end="", flush=True)
    if completed.returncode != 0:
        raise RuntimeError(f"Flutter test failed in {mode} mode")
    matches = RESULT_RE.findall(completed.stdout)
    if len(matches) != 1:
        raise RuntimeError(f"Expected one EP5D result for {mode}, found {len(matches)}")
    result = json.loads(matches[0])
    if result.get("mode") != mode:
        raise RuntimeError(f"Unexpected mode result: {result.get('mode')}")
    return result


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--runs", type=int, default=5)
    parser.add_argument(
        "--output",
        type=Path,
        default=Path("build/espectro_perf/ep5/report_appdata.json"),
    )
    args = parser.parse_args()
    if args.runs < 1:
        parser.error("--runs must be positive")
    if not Path("build/espectro_perf/ep5/catalog.epack").is_file():
        raise SystemExit("Missing build/espectro_perf/ep5/catalog.epack; run EP5b first")

    samples: dict[str, list[dict[str, object]]] = {"json": [], "pack": []}
    expected_signature: str | None = None
    expected_shape: tuple[object, ...] | None = None
    for index in range(args.runs):
        order = ("json", "pack") if index % 2 == 0 else ("pack", "json")
        for mode in order:
            result = run_mode(mode)
            signature = result.get("signature")
            if expected_signature is None:
                expected_signature = str(signature)
            elif signature != expected_signature:
                raise RuntimeError(
                    f"Model/ranking signature mismatch in {mode}: {signature} != {expected_signature}"
                )
            shape = tuple(
                result.get(key)
                for key in ("questions", "currents", "atlas_entries", "subjects")
            )
            if expected_shape is None:
                expected_shape = shape
            elif shape != expected_shape:
                raise RuntimeError(f"Catalog shape mismatch: {shape} != {expected_shape}")
            samples[mode].append(result)
            emit("RUN", {"run": index + 1, **result})

    medians = {
        mode: {
            metric: statistics.median(float(sample[metric]) for sample in runs)
            for metric in METRICS
        }
        for mode, runs in samples.items()
    }
    report = {
        "environment": {
            "platform": sys.platform,
            "runs": args.runs,
            "runner": "fresh flutter test process per mode and run",
            "rss_source": "ProcessInfo.currentRss",
        },
        "samples": samples,
        "medians": medians,
        "match": {
            "signature": expected_signature,
            "shape": expected_shape,
        },
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, sort_keys=True) + "\n", encoding="utf-8")
    emit("MEDIANS", medians)
    emit("MATCH", report["match"])


if __name__ == "__main__":
    main()
