# SPDX-License-Identifier: MIT
"""Sarathi contracts: versioned OpenAPI and JSON Schema files, with generated Pydantic models, shared by the
Sarathi ERP adapter and Sarathi Core. Each major version lives in its own subpackage (v1, later v2) and is never
edited once published; a breaking change is a new major."""
from ._version import __version__

__all__ = ["__version__"]
