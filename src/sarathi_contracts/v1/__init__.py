# SPDX-License-Identifier: MIT
"""Contracts, major version 1: schemas/ (JSON Schema 2020-12), examples/, openapi.yaml and models/ (generated)."""
import json
from pathlib import Path

MAJOR = 1
HERE = Path(__file__).resolve().parent
CONTRACTS = ("InvoiceSummary", "StockEntrySummary", "WorkOrderSummary", "StockForecast", "WorkOrderProposal", "PurchaseOrderProposal", "EventEnvelope", "CommandEnvelope",
             "CommandResult", "TokenClaims")


def schema_path(name: str) -> Path:
    """The JSON Schema file of a contract (or of `common`)."""
    return HERE / "schemas" / f"{name}.json"


def load_schema(name: str) -> dict:
    return json.loads(schema_path(name).read_text())


def openapi_path() -> Path:
    return HERE / "openapi.yaml"
