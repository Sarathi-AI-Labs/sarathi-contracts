# SPDX-License-Identifier: MIT
"""Story P3-01: the package ships its schemas, its examples and its OpenAPI file, and its version is the one source."""
import re
import tomllib

import sarathi_contracts
from conftest import ROOT, SCHEMAS, V1
from sarathi_contracts import v1


def test_the_version_is_semantic_and_the_package_reads_it_from_one_place():
    assert re.fullmatch(r"\d+\.\d+\.\d+", sarathi_contracts.__version__)
    project = tomllib.loads((ROOT / "pyproject.toml").read_text())["project"]
    assert "version" in project["dynamic"] and project["name"] == "sarathi-contracts"
    assert project["license"] == "MIT"


def test_the_major_version_of_the_package_is_the_contract_directory():
    major = sarathi_contracts.__version__.split(".")[0]
    assert (ROOT / "src" / "sarathi_contracts" / f"v{major}").is_dir()
    assert v1.MAJOR == 1 and sarathi_contracts.__version__.startswith("1.")


def test_the_helpers_find_the_files():
    assert v1.schema_path("InvoiceSummary") == SCHEMAS / "InvoiceSummary.json"
    assert v1.load_schema("TokenClaims")["title"] == "TokenClaims"
    assert v1.openapi_path() == V1 / "openapi.yaml"
    assert "InvoiceSummary" in v1.CONTRACTS


def test_package_data_lists_the_json_and_yaml_files():
    cfg = tomllib.loads((ROOT / "pyproject.toml").read_text())["tool"]["setuptools"]["package-data"]["sarathi_contracts"]
    assert any("schemas/*.json" in p for p in cfg) and any("openapi.yaml" in p for p in cfg)
