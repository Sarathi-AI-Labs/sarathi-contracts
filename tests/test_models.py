# SPDX-License-Identifier: MIT
"""Story P3-01: the generated Pydantic models round-trip the examples, reject the bad ones, and match the schemas."""
import importlib
import json
import subprocess
import sys

import pytest
from conftest import CONTRACTS, EXAMPLES, ROOT, V1, example

pydantic = pytest.importorskip("pydantic")


def model(name):
    return getattr(importlib.import_module(f"sarathi_contracts.v1.models.{name}"), name)


@pytest.mark.parametrize("path", sorted(EXAMPLES.glob("*.valid*.json")), ids=lambda p: p.name)
def test_models_round_trip_every_valid_example(path):
    data = example(path)
    m = model(path.name.split(".")[0]).model_validate(data)
    assert json.loads(m.model_dump_json(exclude_none=True)) == data


# Rules a model cannot say (an `if/then`, uniqueItems): rules.py covers them, test_rules.py.
RULES_ONLY = {("EventEnvelope", "payload-for-another-type"), ("CommandEnvelope", "user-without-reference"), ("CommandEnvelope", "payload-does-not-match-type"), ("CommandResult", "created-without-document"),
              ("CommandResult", "failed-without-error"), ("TokenClaims", "duplicate-capability")}


def _invalid(rules_only: bool):
    return [p for p in sorted(EXAMPLES.glob("*.invalid.*.json"))
            if ((p.name.split(".")[0], p.name.split(".")[2]) in RULES_ONLY) == rules_only]


@pytest.mark.parametrize("path", _invalid(False), ids=lambda p: p.name)
def test_models_reject_the_invalid_examples_the_shape_can_express(path):
    with pytest.raises(pydantic.ValidationError):
        model(path.name.split(".")[0]).model_validate(example(path))


@pytest.mark.parametrize("path", _invalid(True), ids=lambda p: p.name)
def test_the_rest_are_caught_by_the_rules_module(path):
    from sarathi_contracts.v1 import rules
    name, data = path.name.split(".")[0], example(path)
    problems = {"CommandEnvelope": rules.command_problems, "CommandResult": rules.result_problems,
                "TokenClaims": rules.token_problems, "EventEnvelope": rules.event_problems}[name](data)
    assert problems, path.name


def test_every_contract_has_a_model_with_the_schemas_required_fields():
    for name in CONTRACTS:
        schema = json.loads((V1 / "schemas" / f"{name}.json").read_text())
        fields = model(name).model_fields
        assert set(schema["properties"]) == set(fields), name
        assert {k for k, f in fields.items() if f.is_required()} == set(schema["required"]), name


def test_money_stays_a_string_so_it_never_becomes_a_float():
    inv = model("InvoiceSummary").model_validate(example(EXAMPLES / "InvoiceSummary.valid.json"))
    assert inv.grand_total.root == "11800.00"


def test_the_committed_models_are_what_the_generator_makes_from_the_schemas():
    pytest.importorskip("datamodel_code_generator")
    proc = subprocess.run([sys.executable, str(ROOT / "scripts" / "generate_models.py"), "--check"],
                          capture_output=True, text=True)
    assert proc.returncode == 0, proc.stdout + proc.stderr
