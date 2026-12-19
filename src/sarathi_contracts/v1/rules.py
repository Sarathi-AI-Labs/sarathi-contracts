# SPDX-License-Identifier: MIT
"""The rules JSON Schema validates but a generated model cannot say: conditionals and the token lifetime.
Each function takes the plain dict and returns a list of problems, empty when the value is fine."""

MAX_TOKEN_SECONDS = 300


def command_problems(cmd: dict) -> list[str]:
    problems = []
    if cmd.get("mode") == "user_initiated" and not cmd.get("user_request_ref"):
        problems.append("a user_initiated command needs user_request_ref")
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
    span = claims["exp"] - claims["iat"]
    if span <= 0:
        problems.append("exp must be after iat")
    elif span > MAX_TOKEN_SECONDS:
        problems.append(f"exp is {span} seconds after iat; the most allowed is {MAX_TOKEN_SECONDS}")
    capabilities = claims.get("capabilities", [])
    if len(set(capabilities)) != len(capabilities):
        problems.append("capabilities lists a capability twice")
    return problems
