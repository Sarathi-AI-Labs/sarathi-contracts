# sarathi-contracts
Versioned OpenAPI and JSON Schema contracts shared by Sarathi adapters and Core

**Team members:** the developer rules are in `docs/DEV_RULES.md` in the private `sarathi-erp` repository (you need access to read them). In this public repo, contributions follow `CONTRIBUTING.md`.

MIT licence. The two sides never share code, only these files: the Frappe adapter writes events and runs commands in this
format, and Sarathi Core reads and sends the same. Contracts use Sarathi business terms (`InvoiceSummary`, `StockForecast`,
`WorkOrderProposal`), never raw DocType JSON or table names.

## What is in version 1

| Contract | What it is |
| --- | --- |
| `InvoiceSummary` | A sales or purchase invoice: party, totals, lines. The payload of `invoice.submitted` and `invoice.cancelled` |
| `StockForecast` | Core's demand forecast for one item |
| `WorkOrderProposal` | A Work Order Core proposes; always a draft for a person to approve |
| `EventEnvelope` | What the adapter's outbox sends: id, type, version, tenant, aggregate and its version, payload |
| `CommandEnvelope` / `CommandResult` | A signed, versioned command from Core, and the adapter's answer |
| `TokenClaims` | The claims of the signed token between the two sides |
| `openapi.yaml` | The two HTTPS interfaces: `POST /v1/events` (Core) and `POST /v1/commands` (adapter) |

Files, under `src/sarathi_contracts/v1/`: `schemas/*.json` (JSON Schema 2020-12, the source), `examples/` (a `.valid.json`
and `.invalid.<why>.json` for each contract), `openapi.yaml`, `models/` (generated, never edited by hand) and `rules.py`
(the few rules JSON Schema validates but a model cannot say: a user command needs the user's signed reference; the token
lives at most 300 seconds).

Money and quantities are **decimal strings** (`"11800.00"`), never floats. No contract carries tax or identity numbers.

## Install

From a release tag (a package is built from the tag; the tag is the version):

```bash
pip install "git+https://github.com/Sarathi-AI-Labs/sarathi-contracts@v1.0.0"
```

```python
from sarathi_contracts.v1.models.EventEnvelope import EventEnvelope

event = EventEnvelope.model_validate(received_json)
```

The only runtime dependency is `pydantic` (MIT).

## Versions

Semantic versioning. A major version has its own directory (`v1`, later `v2`) and **a published version is never edited**.

- **Patch** (1.0.1): wording, examples, tooling. No schema meaning changes.
- **Minor** (1.1.0): additions only: a new optional property, a new contract, a new enum value, a looser limit. Readers ignore properties they do not know.
- **Major** (2.0.0): anything that rejects something version 1 accepted: removing a property, a file or an enum value, a new required property, a changed type, `$ref`, pattern or tighter limit. It goes in a new `v2` directory, and Core supports the current and the previous major at the same time (architecture section 6.3).

`scripts/check_compat.py` enforces this: the release workflow compares the new schemas with the previous release of the
same major and fails on a breaking change.

## Working here

```bash
python -m pip install -r requirements-dev.txt     # tools, pinned
python -m pytest tests -q
python scripts/generate_models.py                 # after changing a schema
python scripts/generate_models.py --check         # CI: the committed models match the schemas
```

To release: raise `__version__` in `src/sarathi_contracts/_version.py`, merge to `develop` then `main`, and push the tag
`vX.Y.Z`. The release workflow checks the tag equals the version, runs the tests and the compatibility check, builds the
wheel and creates the GitHub release. Never move or delete a published tag.
