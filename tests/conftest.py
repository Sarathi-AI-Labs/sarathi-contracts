# SPDX-License-Identifier: MIT
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))

V1 = ROOT / "src" / "sarathi_contracts" / "v1"
SCHEMAS = V1 / "schemas"
EXAMPLES = V1 / "examples"
CONTRACTS = ["InvoiceSummary", "StockEntrySummary", "WorkOrderSummary", "StockForecast", "WorkOrderProposal", "PurchaseOrderProposal", "EventEnvelope", "CommandEnvelope",
             "CommandResult", "TokenClaims"]


@pytest.fixture(scope="session")
def validator():
    """validate(name, data) -> list of error messages, resolving the schemas' $refs from the files."""
    from jsonschema import Draft202012Validator
    from referencing import Registry, Resource
    from referencing.jsonschema import DRAFT202012

    registry = Registry()
    for path in SCHEMAS.glob("*.json"):
        registry = registry.with_resource(path.name, Resource.from_contents(json.loads(path.read_text()), DRAFT202012))

    def validate(name: str, data) -> list[str]:
        v = Draft202012Validator({"$ref": f"{name}.json"}, registry=registry,
                                 format_checker=Draft202012Validator.FORMAT_CHECKER)
        return [e.message for e in v.iter_errors(data)]

    return validate


def example(path: Path):
    return json.loads(path.read_text())
