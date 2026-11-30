#!/usr/bin/env python3
"""Stamp the final web bundle with its Git revision and asset fingerprints."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess

ROOT = Path(__file__).resolve().parents[2]
META = re.compile(r'(<meta name="espectro-build" content=")[^"]*(">)')
FILES = ("index.html", "flutter_bootstrap.js", "main.dart.js", "espectro_sw.js")


def git(*args):
    return subprocess.check_output(
        ["git", "-C", str(ROOT), *args], text=True
    ).strip()


def stamp(build, commit, tracked_dirty):
    if not re.fullmatch(r"[0-9a-f]{40}", commit):
        raise ValueError("Expected a full Git commit SHA")
    for name in FILES:
        if not (build / name).is_file():
            raise FileNotFoundError(build / name)
    index = build / "index.html"
    html = index.read_text(encoding="utf-8")
    html, count = META.subn(
        lambda m: m.group(1) + commit + ("-dirty" if tracked_dirty else "") + m.group(2),
        html,
    )
    if count != 1:
        raise ValueError("Expected exactly one espectro-build meta tag")
    index.write_text(html, encoding="utf-8")
    manifest = {
        "commit": commit,
        "trackedDirty": tracked_dirty,
        "files": {
            name: {
                "sha256": hashlib.sha256((build / name).read_bytes()).hexdigest(),
                "bytes": (build / name).stat().st_size,
            }
            for name in FILES
        },
    }
    (build / "release.json").write_text(
        json.dumps(manifest, indent=2) + "\n", encoding="utf-8"
    )
    return manifest


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("build", type=Path)
    args = parser.parse_args()
    manifest = stamp(
        args.build, git("rev-parse", "HEAD"),
        bool(git("status", "--porcelain", "--untracked-files=no")),
    )
    print(json.dumps(manifest))


if __name__ == "__main__":
    main()
