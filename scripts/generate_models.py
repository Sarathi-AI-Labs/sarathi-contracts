#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Generate the Pydantic models of a contract version from its JSON Schemas (story P3-01).

  python3 scripts/generate_models.py [--major 1]     write src/sarathi_contracts/v<N>/models/
  python3 scripts/generate_models.py --check         fail if the committed models differ from the schemas

The schemas are the source; the models are generated and never edited by hand. Needs datamodel-code-generator
(MIT) and its formatters at the versions in requirements-dev.txt. Exit codes: 0 ok, 1 differ, 2 usage or tool problem.
"""
from __future__ import annotations

import argparse
import filecmp
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
HEADER = "# SPDX-License-Identifier: MIT\n"
OPTIONS = ["--input-file-type", "jsonschema", "--output-model-type", "pydantic_v2.BaseModel", "--use-annotated",
           "--disable-timestamp", "--formatters", "black", "isort", "--target-python-version", "3.11"]


def generate(schemas: Path, out: Path) -> None:
    proc = subprocess.run([sys.executable, "-m", "datamodel_code_generator", "--input", str(schemas), "--output", str(out),
                           *OPTIONS], capture_output=True, text=True)
    if proc.returncode != 0:
        raise SystemExit(f"datamodel-codegen failed:\n{proc.stderr[-2000:]}")
    for py in sorted(out.glob("*.py")):
        body = py.read_text()
        py.write_text(HEADER + body)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--major", type=int, default=1)
    ap.add_argument("--check", action="store_true")
    args = ap.parse_args(argv)
    version_dir = ROOT / "src" / "sarathi_contracts" / f"v{args.major}"
    if not (version_dir / "schemas").is_dir():
        print(f"no schemas for major version {args.major}", file=sys.stderr)
        return 2
    committed = version_dir / "models"
    with tempfile.TemporaryDirectory() as tmp:
        fresh = Path(tmp) / "models"
        try:
            generate(version_dir / "schemas", fresh)
        except SystemExit as exc:
            print(exc, file=sys.stderr)
            return 2
        if not args.check:
            shutil.rmtree(committed, ignore_errors=True)
            shutil.copytree(fresh, committed)
            print(f"wrote {len(list(committed.glob('*.py')))} modules to {committed.relative_to(ROOT)}")
            return 0
        names = {p.name for p in fresh.glob("*.py")} | {p.name for p in committed.glob("*.py")}
        stale = sorted(n for n in names if not (fresh / n).exists() or not (committed / n).exists()
                       or not filecmp.cmp(fresh / n, committed / n, shallow=False))
        if stale:
            print("the committed models differ from the schemas: " + ", ".join(stale))
            print("run: python3 scripts/generate_models.py")
            return 1
        print(f"models of v{args.major} match the schemas")
        return 0


if __name__ == "__main__":
    sys.exit(main())
