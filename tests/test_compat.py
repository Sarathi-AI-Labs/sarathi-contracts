# SPDX-License-Identifier: MIT
"""Story P3-01: semantic versioning is enforced. Inside one major version a change may add, never take away or tighten."""
import copy
import json

import check_compat as cc
import pytest
from conftest import SCHEMAS

BASE = {
    "type": "object", "required": ["a"],
    "properties": {"a": {"type": "string", "maxLength": 10, "pattern": "^x"}, "b": {"enum": ["one", "two"]},
                   "c": {"type": "integer", "minimum": 1}, "d": {"$ref": "common.json#/$defs/Decimal"}},
}


def changed(fn):
    new = copy.deepcopy(BASE)
    fn(new)
    return cc.breaking_changes(BASE, new)


def test_no_change_and_additions_are_fine():
    assert cc.breaking_changes(BASE, BASE) == []
    assert changed(lambda s: s["properties"].update(e={"type": "string"})) == []
    assert changed(lambda s: s["properties"]["b"]["enum"].append("three")) == []
    assert changed(lambda s: s["properties"]["a"].update(maxLength=20)) == []
    assert changed(lambda s: s["properties"]["c"].update(minimum=0)) == []
    assert changed(lambda s: s["properties"]["a"].update(description="words only")) == []


@pytest.mark.parametrize("name,fn,fragment", [
    ("property removed", lambda s: s["properties"].pop("b"), "properties.b: removed"),
    ("new required", lambda s: s["required"].append("c"), "now required: c"),
    ("type changed", lambda s: s["properties"]["a"].update(type="integer"), "properties.a.type"),
    ("enum value removed", lambda s: s["properties"]["b"]["enum"].remove("two"), "enum value removed: two"),
    ("max length lowered", lambda s: s["properties"]["a"].update(maxLength=5), "properties.a.maxLength"),
    ("minimum raised", lambda s: s["properties"]["c"].update(minimum=2), "properties.c.minimum"),
    ("pattern changed", lambda s: s["properties"]["a"].update(pattern="^y"), "properties.a.pattern"),
    ("pattern added", lambda s: s["properties"]["c"].update(pattern="^1"), "properties.c.pattern"),
    ("ref changed", lambda s: s["properties"]["d"].update({"$ref": "common.json#/$defs/Currency"}), "properties.d.$ref"),
    ("constraint added", lambda s: s["properties"]["c"].update(maximum=9), "properties.c.maximum"),
    ("const changed", lambda s: s["properties"]["a"].update({"const": "z"}), "properties.a.const"),
])
def test_breaking_changes_are_named_with_their_path(name, fn, fragment):
    problems = changed(fn)
    assert problems and any(fragment in p for p in problems), (name, problems)


def test_a_removed_file_and_a_removed_definition_are_breaking(tmp_path):
    old, new = tmp_path / "old", tmp_path / "new"
    old.mkdir(), new.mkdir()
    (old / "A.json").write_text(json.dumps(BASE))
    (old / "B.json").write_text(json.dumps(BASE))
    (new / "A.json").write_text(json.dumps(BASE))
    assert cc.compare_dirs(old, new) == ["B.json: the schema file is removed"]
    (new / "B.json").write_text(json.dumps(BASE))
    (new / "C.json").write_text(json.dumps(BASE))
    assert cc.compare_dirs(old, new) == []
    d = copy.deepcopy(BASE)
    d["$defs"] = {"X": {"type": "string"}}
    (old / "A.json").write_text(json.dumps(d))
    assert any("$defs.X: removed" in p for p in cc.compare_dirs(old, new))


def test_the_current_schemas_are_compatible_with_themselves_and_the_check_runs_from_the_command_line(tmp_path):
    assert cc.compare_dirs(SCHEMAS, SCHEMAS) == []
    assert cc.main([str(SCHEMAS), str(SCHEMAS)]) == 0
    broken = tmp_path / "broken"
    broken.mkdir()
    for p in SCHEMAS.glob("*.json"):
        data = json.loads(p.read_text())
        if p.name == "TokenClaims.json":
            data["required"].append("new_field")
        (broken / p.name).write_text(json.dumps(data))
    assert cc.main([str(SCHEMAS), str(broken)]) == 1
    assert cc.main([str(SCHEMAS)]) == 2


def test_combinators_of_a_different_length_are_judged_branch_by_branch():
    old = {"anyOf": [{"type": "string"}, {"type": "integer"}]}
    assert cc.breaking_changes(old, {"anyOf": [{"type": "string"}, {"type": "integer"}, {"type": "null"}]}) == []  # a wider choice
    removed = cc.breaking_changes(old, {"anyOf": [{"type": "string"}]})
    assert any("anyOf[1]" in m and "removed or narrowed" in m for m in removed)
    narrowed = cc.breaking_changes({"oneOf": [{"type": "string"}, {"type": "string", "maxLength": 9}]},
                                   {"oneOf": [{"type": "string", "maxLength": 3}]})
    assert narrowed and all("oneOf[" in m for m in narrowed)
    grown = cc.breaking_changes({"allOf": [{"type": "object"}]}, {"allOf": [{"type": "object"}, {"required": ["x"]}]})
    assert any("allOf grew" in m for m in grown)
