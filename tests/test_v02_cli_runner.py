from __future__ import annotations

import json
import subprocess
import sys
from copy import deepcopy
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]

SAMPLE = (
    ROOT
    / "sample_data"
    / "bad_employee_lookup.csv"
)

LOOKUP_PROFILE = (
    ROOT
    / "profiles"
    / "lookup_join.json"
)

DEFAULT_PROFILE = (
    ROOT
    / "profiles"
    / "default.json"
)

CLI = ROOT / "salt_map_lite_v02.py"
RUNNER = ROOT / "scripts" / "run_user_csv.ps1"


def run_cli(*arguments: object) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [
            sys.executable,
            str(CLI),
            *[str(argument) for argument in arguments],
        ],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=False,
    )


def test_cli_default_profile_generates_markdown_and_json(tmp_path):
    markdown_path = tmp_path / "default.md"
    json_path = tmp_path / "default.json"

    completed = run_cli(
        SAMPLE,
        "--out",
        markdown_path,
        "--json-out",
        json_path,
    )

    assert completed.returncode == 0, completed.stderr
    assert "PROFILE/EVIDENCE PASS" in completed.stdout
    assert markdown_path.exists()
    assert json_path.exists()

    report = json.loads(
        json_path.read_text(encoding="utf-8")
    )

    markdown = markdown_path.read_text(
        encoding="utf-8"
    )

    assert report["profile"]["name"] == "default"
    assert report["finding_count"] == 12
    assert report["group_count"] == 3

    assert markdown.startswith(
        "# SALT-MAP Lite v0.2 Evidence Report"
    )
    assert "## What to inspect first" in markdown


def test_cli_explicit_profile_is_applied(tmp_path):
    markdown_path = tmp_path / "lookup.md"
    json_path = tmp_path / "lookup.json"

    completed = run_cli(
        SAMPLE,
        "--profile",
        LOOKUP_PROFILE,
        "--out",
        markdown_path,
        "--json-out",
        json_path,
    )

    assert completed.returncode == 0, completed.stderr

    report = json.loads(
        json_path.read_text(encoding="utf-8")
    )

    assert (
        report["profile"]["name"]
        == "lookup_join"
    )

    assert report["profile_hash"].startswith(
        "profile:sha256:"
    )

    employee_findings = [
        finding
        for finding in report["findings"]
        if finding["column"] == "employee_id"
    ]

    assert employee_findings
    assert all(
        finding["semantic_source"]
        == "user_override"
        for finding in employee_findings
    )


def test_cli_invalid_profile_fails_loud(tmp_path):
    profile = json.loads(
        DEFAULT_PROFILE.read_text(
            encoding="utf-8-sig"
        )
    )

    broken = deepcopy(profile)

    broken["columns"]["employee_id"] = {
        "semantic_type": "unsupported_magic_type",
        "normalization": {},
        "severity_overrides": {},
    }

    profile_path = tmp_path / "broken.json"

    profile_path.write_text(
        json.dumps(
            broken,
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )

    completed = run_cli(
        SAMPLE,
        "--profile",
        profile_path,
        "--out",
        tmp_path / "should_not_exist.md",
        "--json-out",
        tmp_path / "should_not_exist.json",
    )

    assert completed.returncode == 2
    assert "FAIL-LOUD" in completed.stderr
    assert (
        "UNSUPPORTED_SEMANTIC_TYPE"
        in completed.stderr
    )


def test_powershell_runner_exposes_v02_profile_contract():
    script = RUNNER.read_text(
        encoding="utf-8-sig"
    )

    assert "[string]$InputPath" in script
    assert "[string]$ProfilePath" in script
    assert "[string]$IntegrityMode" in script
    assert "salt_map_lite_v02.py" in script
    assert "--profile" in script
    assert "--integrity-mode" in script
    assert "$analysisExitCode -eq 1" in script
    assert "$analysisExitCode -eq 2" in script
    assert ".integrity.md" in script
    assert ".integrity.json" in script
    assert "PASS WITH WARNINGS" in script
    assert "_v02_report.md" in script
    assert "_v02_report.json" in script

def test_v02_release_docs_preserve_integrity_claim_boundary():
    readme = (
        ROOT / "README.md"
    ).read_text(
        encoding="utf-8-sig"
    )

    scope = (
        ROOT / "docs" / "v0.2_scope.md"
    ).read_text(
        encoding="utf-8-sig"
    )

    integrity_doc = (
        ROOT / "docs" / "integrity_gate.md"
    ).read_text(
        encoding="utf-8-sig"
    )

    testing_doc = (
        ROOT / "docs" / "testing_feedback.md"
    ).read_text(
        encoding="utf-8-sig"
    )

    assert "## Optional Integrity Gate" in readme
    assert "-IntegrityMode warn" in readme
    assert "-IntegrityMode enforce" in readme

    assert (
        "It does not prove the actual runtime execution path."
        in scope
    )

    assert (
        "Actual runtime append-only event recording"
        in scope
    )

    assert "### warn" in integrity_doc
    assert "### enforce" in integrity_doc

    assert (
        "It does not record or prove the actual runtime execution path."
        in integrity_doc
    )

    assert (
        "Explicit exclusion of actual runtime execution proof."
        in testing_doc
    )

