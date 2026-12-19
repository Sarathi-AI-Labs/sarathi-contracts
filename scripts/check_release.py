#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Release checks for sarathi-contracts (story P3-01): a package is published from a git tag, and the tag is the version.

  python3 scripts/check_release.py vX.Y.Z             the tag is `v` + the package version and its major directory exists
  python3 scripts/check_release.py --previous vX.Y.Z  print the highest earlier tag of the same major (read from `git tag`), or nothing

Exit codes: 0 ok, 1 the tag does not match, 2 usage.
"""
from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TAG = re.compile(r"^v(\d+)\.(\d+)\.(\d+)$")


def parse(tag: str) -> tuple[int, int, int] | None:
    m = TAG.match(tag)
    return tuple(int(x) for x in m.groups()) if m else None


def package_version(root: Path = ROOT) -> str:
    text = (root / "src" / "sarathi_contracts" / "_version.py").read_text()
    m = re.search(r'__version__\s*=\s*"(\d+\.\d+\.\d+)"', text)
    if not m:
        raise ValueError("no __version__ in src/sarathi_contracts/_version.py")
    return m.group(1)


def problems(tag: str, root: Path = ROOT) -> list[str]:
    parsed = parse(tag)
    if not parsed:
        return [f"{tag!r} is not a release tag (vMAJOR.MINOR.PATCH)"]
    out = []
    version = package_version(root)
    if tag != f"v{version}":
        out.append(f"tag {tag} does not match the package version {version}")
    if not (root / "src" / "sarathi_contracts" / f"v{parsed[0]}").is_dir():
        out.append(f"no contract directory v{parsed[0]} for tag {tag}")
    return out


def previous_tag(tags: list[str], current: str) -> str | None:
    cur = parse(current)
    if not cur:
        return None
    earlier = [(parse(t), t) for t in tags if parse(t) and parse(t)[0] == cur[0] and parse(t) < cur]
    return max(earlier)[1] if earlier else None


def main(argv: list[str] | None = None) -> int:
    args = sys.argv[1:] if argv is None else argv
    if len(args) == 2 and args[0] == "--previous":
        tags = subprocess.run(["git", "tag"], cwd=ROOT, capture_output=True, text=True, check=True).stdout.split()
        prev = previous_tag(tags, args[1])
        if prev:
            print(prev)
        return 0
    if len(args) != 1:
        print(__doc__, file=sys.stderr)
        return 2
    found = problems(args[0])
    for p in found:
        print(f"FAIL {p}")
    if not found:
        print(f"OK   {args[0]} is the package version")
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main())
