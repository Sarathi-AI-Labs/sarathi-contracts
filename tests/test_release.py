# SPDX-License-Identifier: MIT
"""Story P3-01: the package is published from a git tag, and the tag is the version."""
import re
from pathlib import Path

import check_release as cr
import yaml
from conftest import ROOT


def test_the_tag_must_be_the_package_version_and_its_major_directory_must_exist():
    version = cr.package_version()
    assert cr.problems(f"v{version}") == []
    assert any("no contract directory v9" in p for p in cr.problems("v9.0.0"))
    assert any("not a release tag" in p for p in cr.problems("1.0.0"))
    assert any("not a release tag" in p for p in cr.problems("v1.0"))
    assert any("does not match" in p for p in cr.problems("v1.99.0"))


def test_the_previous_tag_is_the_highest_earlier_one_of_the_same_major():
    tags = ["v1.0.0", "v1.1.0", "v1.1.1", "v2.0.0", "v0.9.0", "junk", "v1.10.0"]
    assert cr.previous_tag(tags, "v1.1.1") == "v1.1.0"
    assert cr.previous_tag(tags, "v1.10.0") == "v1.1.1"
    assert cr.previous_tag(tags, "v1.0.0") is None
    assert cr.previous_tag(tags, "v2.0.1") == "v2.0.0"
    assert cr.previous_tag(tags, "v2.0.0") is None
    assert cr.previous_tag(tags, "junk") is None


def test_the_release_workflow_runs_on_a_version_tag_checks_then_builds_and_attaches_the_package():
    text = (ROOT / ".github" / "workflows" / "release.yml").read_text()
    doc = yaml.safe_load(text)
    assert doc[True]["push"]["tags"] == ["v[0-9]+.[0-9]+.[0-9]+"]
    assert doc["permissions"] == {"contents": "read"}
    job = doc["jobs"]["release"]
    assert job["permissions"] == {"contents": "write"}
    order = [s.get("name", "") for s in job["steps"]]
    for earlier, later in [("tag", "tests"), ("tests", "models"), ("models", "compat"), ("compat", "wheel"),
                           ("wheel", "GitHub release")]:
        i = next(i for i, n in enumerate(order) if earlier.lower() in n.lower())
        j = next(i for i, n in enumerate(order) if later.lower() in n.lower())
        assert i < j, (earlier, later)
    assert "check_release.py" in text and "check_compat.py" in text and "generate_models.py --check" in text
    assert "gh release create" in text and "pip wheel" in text
    assert "fetch-depth: 0" in text


def test_every_action_is_pinned_to_a_full_commit():
    for path in (ROOT / ".github" / "workflows").glob("*.yml"):
        for line in path.read_text().splitlines():
            m = re.search(r"uses:\s*(\S+)", line)
            if m:
                assert re.search(r"@[0-9a-f]{40}$", m.group(1)), (path.name, line)


def test_ci_runs_the_tests_and_the_generated_models_check_on_every_pull_request():
    text = (ROOT / ".github" / "workflows" / "ci.yml").read_text()
    assert "pytest" in text and "generate_models.py --check" in text and "requirements-dev.txt" in text
    assert "check_headers.py --expect MIT" in text


def test_dev_requirements_are_pinned_exactly():
    for line in Path(ROOT / "requirements-dev.txt").read_text().splitlines():
        if line.strip() and not line.startswith("#"):
            assert "==" in line, line
