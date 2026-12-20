#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Semantic-versioning check for the contract schemas (story P3-01).

  python3 scripts/check_compat.py BASELINE_SCHEMAS_DIR CURRENT_SCHEMAS_DIR

Inside one major version a schema may gain optional properties, enum values and looser limits; it may never lose a
property, a file or an enum value, gain a required property, or change a type, `$ref`, `const`, pattern or limit in a way that
rejects something the baseline accepted. Such a change needs a new major version (a new `vN` directory). The baseline is
the schemas of the previous release of the same major version (release.yml extracts them from the git tag).
Exit codes: 0 compatible, 1 breaking changes, 2 usage.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

# limit -> "lower" means a lower new value is stricter; "higher" means a higher new value is stricter.
LIMITS = {"minimum": "higher", "exclusiveMinimum": "higher", "minLength": "higher", "minItems": "higher",
          "minProperties": "higher", "maximum": "lower", "exclusiveMaximum": "lower", "maxLength": "lower",
          "maxItems": "lower", "maxProperties": "lower"}
EXACT = ("type", "$ref", "const", "pattern", "format", "uniqueItems", "additionalProperties")
CHILDREN = ("properties", "$defs", "patternProperties")
SCHEMA_KEYS = ("items", "if", "then", "else", "not", "contains")


def _type_set(value) -> set:
    return set(value) if isinstance(value, list) else {value}


def breaking_changes(old, new, path: str = "") -> list[str]:
    """Changes from `old` to `new` that reject something `old` accepted. Paths are dotted, from the schema root."""
    if not isinstance(old, dict) or not isinstance(new, dict):
        return []
    here = path or "(root)"
    out: list[str] = []
    for key in EXACT:
        if key in old and old[key] != new.get(key, _MISSING):
            if key == "type" and key in new and _type_set(old[key]) <= _type_set(new[key]):
                continue
            if key == "additionalProperties" and new.get(key) in (True, _MISSING):
                continue
            if key == "uniqueItems" and not old[key]:
                continue
            out.append(f"{path + '.' if path else ''}{key}: changed from {old[key]!r} to {new.get(key, '(absent)')!r}")
        elif key not in old and key in new:
            if key == "type" or (key == "additionalProperties" and new[key] is not False) or (key == "uniqueItems" and not new[key]):
                if key == "type":
                    out.append(f"{path + '.' if path else ''}type: added {new[key]!r}")
                continue
            out.append(f"{path + '.' if path else ''}{key}: added {new[key]!r}, which rejects values accepted before")
    for key, direction in LIMITS.items():
        if key in new and key not in old:
            out.append(f"{path + '.' if path else ''}{key}: added {new[key]!r}, which rejects values accepted before")
        elif key in old and key in new:
            stricter = new[key] > old[key] if direction == "higher" else new[key] < old[key]
            if stricter:
                out.append(f"{path + '.' if path else ''}{key}: changed from {old[key]!r} to {new[key]!r}, which is stricter")
    if "enum" in old:
        if "enum" not in new:
            pass
        else:
            for value in old["enum"]:
                if value not in new["enum"]:
                    out.append(f"{here}: enum value removed: {value}")
    if "required" in new:
        added = [r for r in new["required"] if r not in old.get("required", [])]
        if added:
            out.append(f"{here}: now required: {', '.join(added)}")
    for key in CHILDREN:
        for name, sub in old.get(key, {}).items():
            child = f"{path + '.' if path else ''}{key if key == '$defs' else 'properties'}.{name}"
            if name not in new.get(key, {}):
                out.append(f"{child}: removed")
            else:
                out.extend(breaking_changes(sub, new[key][name], child))
    for key in SCHEMA_KEYS:
        if key in old and key in new:
            out.extend(breaking_changes(old[key], new[key], f"{path + '.' if path else ''}{key}"))
    for key in ("allOf", "anyOf", "oneOf"):
        prefix = f"{path + '.' if path else ''}{key}"
        if key in old and key in new:
            if key == "allOf":  # every branch must still hold, so an added branch rejects what was accepted before
                if len(new[key]) > len(old[key]):
                    out.append(f"{here}: allOf grew from {len(old[key])} to {len(new[key])} branches, which rejects values accepted before")
                for i, (o, n) in enumerate(zip(old[key], new[key])):
                    out.extend(breaking_changes(o, n, f"{prefix}[{i}]"))
            elif len(old[key]) == len(new[key]):
                for i, (o, n) in enumerate(zip(old[key], new[key])):
                    out.extend(breaking_changes(o, n, f"{prefix}[{i}]"))
            else:  # anyOf/oneOf of a different length: every old branch must still be accepted by some new branch
                for i, o in enumerate(old[key]):
                    if not any(not breaking_changes(o, n, f"{prefix}[{i}]") for n in new[key]):
                        out.append(f"{prefix}[{i}]: this branch is removed or narrowed")
        elif key in old and key not in new:
            out.append(f"{here}: {key} removed")
    return out


class _Missing:
    def __repr__(self):
        return "(absent)"


_MISSING = _Missing()


def compare_dirs(old_dir: Path, new_dir: Path) -> list[str]:
    problems = []
    for old_file in sorted(Path(old_dir).glob("*.json")):
        new_file = Path(new_dir) / old_file.name
        if not new_file.exists():
            problems.append(f"{old_file.name}: the schema file is removed")
            continue
        for p in breaking_changes(json.loads(old_file.read_text()), json.loads(new_file.read_text())):
            problems.append(f"{old_file.name}: {p}")
    return problems


def main(argv: list[str] | None = None) -> int:
    args = sys.argv[1:] if argv is None else argv
    if len(args) != 2:
        print(__doc__, file=sys.stderr)
        return 2
    problems = compare_dirs(Path(args[0]), Path(args[1]))
    if problems:
        print(f"{len(problems)} breaking change(s); a breaking change needs a new major version:")
        for p in problems:
            print(f"  {p}")
        return 1
    print("compatible: nothing the baseline accepted is rejected")
    return 0


if __name__ == "__main__":
    sys.exit(main())
