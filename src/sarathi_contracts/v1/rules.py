# SPDX-License-Identifier: MIT
"""The rules JSON Schema validates but a generated model cannot say: conditionals and the token lifetime.
Each function takes the plain dict and returns a list of problems, empty when the value is fine."""

MAX_TOKEN_SECONDS = 300


def command_problems(cmd: dict) -> list[str]:
    problems = []
    if cmd.get("mode") == "user_initiated" and not cmd.get("user_request_ref"):
        problems.append("a user_initiated command needs user_request_ref")
    payload = cmd.get("payload") if isinstance(cmd.get("payload"), dict) else {}
    # the payload must be the proposal its command type names: a work order has planned_start, a purchase order required_by
    if cmd.get("command_type") == "workorder.propose" and "planned_start" not in payload:
        problems.append("a workorder.propose payload needs planned_start (it is a WorkOrderProposal)")
    if cmd.get("command_type") == "purchase_order.propose" and "required_by" not in payload:
        problems.append("a purchase_order.propose payload needs required_by (it is a PurchaseOrderProposal)")
    return problems


# event_type -> (aggregate_type, the key that identifies its payload: InvoiceSummary, StockEntrySummary, WorkOrderSummary)
EVENT_KINDS = {"invoice.submitted": ("invoice", "invoice_number"), "invoice.cancelled": ("invoice", "invoice_number"),
               "stock_entry.submitted": ("stock_entry", "entry_number"), "work_order.updated": ("work_order", "work_order_number")}


def event_problems(event: dict) -> list[str]:
    """The payload and aggregate_type must be the ones the event_type names (an unknown event_type is the schema's to refuse)."""
    kind = EVENT_KINDS.get(event.get("event_type"))
    if kind is None:
        return []
    problems = []
    if event.get("aggregate_type") != kind[0]:
        problems.append(f"a {event['event_type']} event has aggregate_type {kind[0]}")
    payload = event.get("payload") if isinstance(event.get("payload"), dict) else {}
    if kind[1] not in payload:
        problems.append(f"a {event['event_type']} payload needs {kind[1]} (it is not the payload of that event type)")
    return problems


def result_problems(res: dict) -> list[str]:
    status = res.get("status")
    problems = []
    if status == "created" and not res.get("document"):
        problems.append("a created result needs a document")
    if status in ("rejected", "failed") and not res.get("error"):
        problems.append(f"a {status} result needs an error")
    return problems


def token_problems(claims: dict) -> list[str]:
    problems = []
    if not all(isinstance(claims.get(k), (int, float)) and not isinstance(claims.get(k), bool) for k in ("iat", "exp")):
        return ["iat and exp must both be present, as numbers"]
    span = claims["exp"] - claims["iat"]
    if span <= 0:
        problems.append("exp must be after iat")
    elif span > MAX_TOKEN_SECONDS:
        problems.append(f"exp is {span} seconds after iat; the most allowed is {MAX_TOKEN_SECONDS}")
    capabilities = claims.get("capabilities", [])
    if len(set(capabilities)) != len(capabilities):
        problems.append("capabilities lists a capability twice")
    return problems
