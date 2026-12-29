# SPDX-License-Identifier: MIT
"""Story P3-01: every schema is valid, every example validates, every planted mistake is caught."""
import json

import pytest
import yaml
from conftest import CONTRACTS, EXAMPLES, SCHEMAS, V1, example
from jsonschema import Draft202012Validator

ALL = CONTRACTS + ["common"]


@pytest.mark.parametrize("name", ALL)
def test_each_schema_is_a_valid_draft_2020_12_schema(name):
    Draft202012Validator.check_schema(json.loads((SCHEMAS / f"{name}.json").read_text()))


def test_the_listed_contracts_are_exactly_the_story_set():
    assert CONTRACTS == ["InvoiceSummary", "StockEntrySummary", "WorkOrderSummary", "StockForecast", "WorkOrderProposal", "PurchaseOrderProposal", "EventEnvelope", "CommandEnvelope",
                         "CommandResult", "TokenClaims"]
    assert sorted(p.stem for p in SCHEMAS.glob("*.json")) == sorted(ALL)


@pytest.mark.parametrize("name", CONTRACTS)
def test_every_contract_has_a_valid_example_and_an_invalid_one(name):
    assert (EXAMPLES / f"{name}.valid.json").is_file()
    assert list(EXAMPLES.glob(f"{name}.invalid.*.json")), f"{name} has no invalid example"


@pytest.mark.parametrize("path", sorted(EXAMPLES.glob("*.valid*.json")), ids=lambda p: p.name)
def test_valid_examples_validate(validator, path):
    assert validator(path.name.split(".")[0], example(path)) == []


@pytest.mark.parametrize("path", sorted(EXAMPLES.glob("*.invalid.*.json")), ids=lambda p: p.name)
def test_invalid_examples_are_rejected(validator, path):
    assert validator(path.name.split(".")[0], example(path)), f"{path.name} should not validate"


def test_every_example_file_is_named_valid_or_invalid():
    for p in EXAMPLES.glob("*.json"):
        parts = p.name.split(".")
        assert parts[0] in CONTRACTS and parts[1] in ("valid", "invalid"), p.name


def test_the_payload_of_an_event_is_checked_against_invoice_summary(validator):
    event = example(EXAMPLES / "EventEnvelope.valid.json")
    event["payload"]["lines"][0]["quantity"] = "ten"
    assert validator("EventEnvelope", event)


def test_money_is_a_decimal_string_never_a_number(validator):
    inv = example(EXAMPLES / "InvoiceSummary.valid.json")
    for bad in (11800.5, "11,800.00", "1e3", "", "12.1234567", "NaN"):
        inv["grand_total"] = bad
        assert validator("InvoiceSummary", inv), bad
    for good in ("0", "-5.25", "11800.123456"):
        inv["grand_total"] = good
        assert validator("InvoiceSummary", inv) == [], good


def test_a_proposal_is_always_a_draft_for_approval(validator):
    p = example(EXAMPLES / "WorkOrderProposal.valid.json")
    for bad in ("0", "0.000", "-3", "abc"):
        p["quantity"] = bad
        assert validator("WorkOrderProposal", p), bad
    p["quantity"] = "0.5"
    assert validator("WorkOrderProposal", p) == []
    p["requires_approval"] = False
    assert validator("WorkOrderProposal", p)


def test_a_purchase_order_proposal_is_always_a_draft_for_approval(validator):
    p = example(EXAMPLES / "PurchaseOrderProposal.valid.json")
    assert validator("PurchaseOrderProposal", p) == []
    for bad in ("0", "-3", "abc"):
        assert validator("PurchaseOrderProposal", {**p, "quantity": bad}), bad
    assert validator("PurchaseOrderProposal", {**p, "requires_approval": False})
    assert validator("PurchaseOrderProposal", {k: v for k, v in p.items() if k == "item_code"})  # the required fields are required


def test_a_command_payload_must_match_its_command_type(validator):
    po = example(EXAMPLES / "CommandEnvelope.valid.purchase-order.json")
    assert validator("CommandEnvelope", po) == []
    assert po["command_type"] == "purchase_order.propose"
    assert validator("CommandEnvelope", {**po, "command_type": "workorder.propose"})  # a purchase order is not a work order
    wo = example(EXAMPLES / "CommandEnvelope.valid.json")
    assert validator("CommandEnvelope", {**wo, "command_type": "purchase_order.propose"})
    assert validator("CommandEnvelope", example(EXAMPLES / "CommandEnvelope.invalid.payload-does-not-match-type.json"))


def test_no_contract_carries_tax_or_identity_numbers():
    forbidden = ("pan", "aadhaar", "gstin", "bank_account", "salary", "password", "secret")
    for p in SCHEMAS.glob("*.json"):
        props = {k.lower() for k in json.dumps(json.loads(p.read_text())).replace('"', " ").replace(":", " ").split()}
        assert not (set(forbidden) & props), (p.name, set(forbidden) & props)


def test_properties_readers_do_not_know_are_allowed_so_a_minor_version_can_add_them(validator):
    inv = example(EXAMPLES / "InvoiceSummary.valid.json")
    inv["added_in_1_1"] = "x"
    assert validator("InvoiceSummary", inv) == []
    for p in SCHEMAS.glob("*.json"):
        assert "additionalProperties" not in p.read_text() or '"additionalProperties": true' in p.read_text()


# ---- the OpenAPI document ----------------------------------------------------------------------------------------------

def test_openapi_is_3_1_names_the_two_interfaces_and_every_ref_resolves():
    doc = yaml.safe_load((V1 / "openapi.yaml").read_text())
    assert doc["openapi"].startswith("3.1")
    assert doc["info"]["version"] == "1.0.0" and doc["info"]["license"]["identifier"] == "MIT"
    run = "/api/method/sarathi_erp_adapter.command_api.run"
    reads = {f"/api/method/sarathi_erp_adapter.{m}" for m in ("core_auth.fetch_records", "snapshot.snapshot_page", "snapshot.events_page", "snapshot.totals_now")}
    assert set(doc["paths"]) == {"/v1/events", run} | reads
    assert all(doc["paths"][p]["post"]["security"] == [{"coreToken": []}] for p in {run} | reads)  # ERRATA 8
    refs = []

    def walk(node):
        if isinstance(node, dict):
            refs.extend(v for k, v in node.items() if k == "$ref")
            for v in node.values():
                walk(v)
        elif isinstance(node, list):
            for v in node:
                walk(v)
    walk(doc)
    assert refs
    for r in refs:
        assert (V1 / r).is_file(), r
    assert set(doc["components"]["schemas"]) == set(CONTRACTS)
    for path in doc["paths"].values():
        assert path["post"]["security"] in ([{"bearerToken": []}], [{"coreToken": []}])  # Adapter to Core; Core to adapter (ERRATA 8)
        assert "401" in path["post"]["responses"]


def test_openapi_bodies_use_the_envelopes():
    doc = yaml.safe_load((V1 / "openapi.yaml").read_text())
    ev = doc["paths"]["/v1/events"]["post"]["requestBody"]["content"]["application/json"]["schema"]["$ref"]
    cmd = doc["paths"]["/api/method/sarathi_erp_adapter.command_api.run"]["post"]["requestBody"]["content"]["application/json"]["schema"]["$ref"]
    assert ev.endswith("EventEnvelope.json") and cmd.endswith("CommandEnvelope.json")


def test_the_schema_itself_refuses_a_payload_of_another_event_type(validator):
    assert validator("EventEnvelope", ex_("EventEnvelope.invalid.payload-for-another-type.json"))
    assert validator("EventEnvelope", ex_("EventEnvelope.valid.stock-entry.json")) == []
    assert validator("EventEnvelope", ex_("EventEnvelope.valid.work-order.json")) == []


def ex_(name):
    return example(EXAMPLES / name)
