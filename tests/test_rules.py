# SPDX-License-Identifier: MIT
"""Story P3-01: the rules a schema or a model cannot say (conditionals, the token lifetime)."""
import copy

from conftest import EXAMPLES, example
from sarathi_contracts.v1 import rules


def ex(name):
    return example(EXAMPLES / name)


def test_a_valid_command_and_result_pass_the_rules():
    assert rules.command_problems(ex("CommandEnvelope.valid.json")) == []
    assert rules.command_problems(ex("CommandEnvelope.valid.autonomous.json")) == []
    assert rules.result_problems(ex("CommandResult.valid.json")) == []
    assert rules.result_problems(ex("CommandResult.valid.rejected.json")) == []


def test_a_user_initiated_command_needs_the_users_signed_reference():
    cmd = copy.deepcopy(ex("CommandEnvelope.valid.json"))
    del cmd["user_request_ref"]
    assert rules.command_problems(cmd) == ["a user_initiated command needs user_request_ref"]


def test_a_result_that_created_something_names_a_draft_and_a_failure_has_an_error():
    res = copy.deepcopy(ex("CommandResult.valid.json"))
    del res["document"]
    assert rules.result_problems(res) == ["a created result needs a document"]
    res = copy.deepcopy(ex("CommandResult.valid.rejected.json"))
    del res["error"]
    assert rules.result_problems(res) == ["a rejected result needs an error"]


def test_a_token_lives_five_minutes_at_most_and_expires_after_it_was_issued():
    claims = copy.deepcopy(ex("TokenClaims.valid.json"))
    assert rules.token_problems(claims) == []
    claims["exp"] = claims["iat"] + 301
    assert rules.token_problems(claims) == ["exp is 301 seconds after iat; the most allowed is 300"]
    claims["exp"] = claims["iat"]
    assert rules.token_problems(claims) == ["exp must be after iat"]
    claims["exp"] = claims["iat"] - 5
    assert rules.token_problems(claims) == ["exp must be after iat"]


def test_a_capability_listed_twice_is_a_problem():
    claims = copy.deepcopy(ex("TokenClaims.valid.json"))
    claims["capabilities"] = ["forecast:read", "forecast:read"]
    assert rules.token_problems(claims) == ["capabilities lists a capability twice"]


def test_a_command_payload_is_the_proposal_its_type_names():
    assert rules.command_problems(ex("CommandEnvelope.valid.purchase-order.json")) == []
    wrong = ex("CommandEnvelope.invalid.payload-does-not-match-type.json")
    assert rules.command_problems(wrong) == ["a purchase_order.propose payload needs required_by (it is a PurchaseOrderProposal)"]
    work = copy.deepcopy(ex("CommandEnvelope.valid.json"))
    work["payload"] = ex("PurchaseOrderProposal.valid.json")
    assert rules.command_problems(work) == ["a workorder.propose payload needs planned_start (it is a WorkOrderProposal)"]


def test_each_event_type_carries_its_own_payload():
    for name in ("EventEnvelope.valid.json", "EventEnvelope.valid.stock-entry.json", "EventEnvelope.valid.work-order.json"):
        assert rules.event_problems(ex(name)) == [], name
    bad = ex("EventEnvelope.invalid.payload-for-another-type.json")
    assert rules.event_problems(bad) == ["a work_order.updated payload needs work_order_number (it is not the payload of that event type)"]
    bad = copy.deepcopy(ex("EventEnvelope.valid.stock-entry.json"))
    bad["aggregate_type"] = "invoice"
    assert rules.event_problems(bad) == ["a stock_entry.submitted event has aggregate_type stock_entry"]


def test_a_token_without_iat_or_exp_is_a_problem_not_a_crash():
    assert rules.token_problems({}) == ["iat and exp must both be present, as numbers"]
    assert rules.token_problems({"iat": 5}) == ["iat and exp must both be present, as numbers"]
    assert rules.token_problems({"iat": "5", "exp": 9}) == ["iat and exp must both be present, as numbers"]
