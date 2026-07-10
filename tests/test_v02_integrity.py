from __future__ import annotations

import json
import subprocess
import sys
from copy import deepcopy
from pathlib import Path

import pytest

import salt_map_lite_v02 as v02
from salt_map_integrity import (
    EXPECTED_SEQUENCE,
    IntegrityError,
    audit_manifest,
    integrity_exit_code,
)


ROOT = Path(__file__).resolve().parents[1]

SAMPLE = (
    ROOT
    / "sample_data"
    / "bad_employee_lookup.csv"
)

CLI = ROOT / "salt_map_lite_v02.py"


def build_warn_result():
    return v02.build_v02_result(
        SAMPLE,
        integrity_mode="warn",
    )


def test_integrity_is_off_by_default():
    result = v02.build_v02_result(SAMPLE)

    assert result["integrity"]["mode"] == "off"
    assert result["integrity"]["status"] == "off"
    assert result["integrity"]["manifest"] is None
    assert result["integrity"]["chain_head"] is None


def test_integrity_manifest_passes_and_is_deterministic():
    first = build_warn_result()
    second = build_warn_result()

    first_integrity = first["integrity"]
    second_integrity = second["integrity"]

    assert first_integrity["status"] == "pass"
    assert first_integrity["chain_head"].startswith(
        "integrity-event:sha256:"
    )

    assert (
        first_integrity["chain_head"]
        == second_integrity["chain_head"]
    )

    assert [
        event["event_type"]
        for event in first_integrity["manifest"]["events"]
    ] == list(EXPECTED_SEQUENCE)


def test_payload_tampering_is_detected():
    result = build_warn_result()
    manifest = deepcopy(
        result["integrity"]["manifest"]
    )

    manifest["events"][1]["payload"]["row_count"] += 1

    audit = audit_manifest(manifest)
    codes = {
        violation["code"]
        for violation in audit["violations"]
    }

    assert audit["status"] == "fail"
    assert (
        "INTEGRITY_PAYLOAD_HASH_MISMATCH"
        in codes
    )
    assert (
        "INTEGRITY_EVENT_HASH_MISMATCH"
        in codes
    )


@pytest.mark.parametrize(
    ("mutation", "expected_code"),
    [
        (
            "missing",
            "INTEGRITY_EVENT_MISSING",
        ),
        (
            "duplicate",
            "INTEGRITY_EVENT_DUPLICATE",
        ),
        (
            "unexpected",
            "INTEGRITY_EVENT_UNEXPECTED",
        ),
        (
            "out_of_order",
            "INTEGRITY_EVENT_OUT_OF_ORDER",
        ),
    ],
)
def test_sequence_failures_are_detected(
    mutation,
    expected_code,
):
    result = build_warn_result()
    manifest = deepcopy(
        result["integrity"]["manifest"]
    )
    events = manifest["events"]

    if mutation == "missing":
        events.pop(2)

    elif mutation == "duplicate":
        events.insert(
            2,
            deepcopy(events[1]),
        )

    elif mutation == "unexpected":
        events[2]["event_type"] = (
            "unexpected_external_event"
        )

    elif mutation == "out_of_order":
        events[1], events[2] = (
            events[2],
            events[1],
        )

    audit = audit_manifest(manifest)

    codes = {
        violation["code"]
        for violation in audit["violations"]
    }

    assert audit["status"] == "fail"
    assert expected_code in codes


def test_integrity_exit_code_contract():
    assert integrity_exit_code(
        "off",
        "off",
    ) == 0

    assert integrity_exit_code(
        "warn",
        "pass",
    ) == 0

    assert integrity_exit_code(
        "enforce",
        "pass",
    ) == 0

    assert integrity_exit_code(
        "warn",
        "fail",
    ) == 1

    assert integrity_exit_code(
        "enforce",
        "fail",
    ) == 2


@pytest.mark.parametrize(
    "mode",
    [
        "warn",
        "enforce",
    ],
)
def test_clean_cli_integrity_modes_pass(
    tmp_path,
    mode,
):
    markdown_path = tmp_path / f"{mode}.md"
    json_path = tmp_path / f"{mode}.json"

    completed = subprocess.run(
        [
            sys.executable,
            str(CLI),
            str(SAMPLE),
            "--integrity-mode",
            mode,
            "--out",
            str(markdown_path),
            "--json-out",
            str(json_path),
        ],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=False,
    )

    assert completed.returncode == 0, completed.stderr
    assert markdown_path.exists()
    assert json_path.exists()

    report = json.loads(
        json_path.read_text(
            encoding="utf-8"
        )
    )

    assert report["integrity"]["mode"] == mode
    assert report["integrity"]["status"] == "pass"
    assert (
        report["integrity"]["audit"]["violations"]
        == []
    )

    markdown = markdown_path.read_text(
        encoding="utf-8"
    )

    assert f"Integrity mode: `{mode}`" in markdown
    assert "Integrity status: `pass`" in markdown

def test_expected_event_count_tampering_is_detected():
    result = build_warn_result()
    manifest = deepcopy(
        result["integrity"]["manifest"]
    )

    manifest["expected_event_count"] = 999

    audit = audit_manifest(manifest)

    codes = {
        violation["code"]
        for violation in audit["violations"]
    }

    assert audit["status"] == "fail"
    assert (
        "INTEGRITY_EXPECTED_COUNT_TAMPERED"
        in codes
    )


@pytest.mark.parametrize(
    ("mode", "status"),
    [
        ("off", "pass"),
        ("off", "fail"),
        ("warn", "off"),
        ("enforce", "off"),
    ],
)
def test_integrity_exit_code_rejects_invalid_states(
    mode,
    status,
):
    with pytest.raises(
        IntegrityError,
        match="INTEGRITY_OUTCOME_INVALID",
    ):
        integrity_exit_code(
            mode,
            status,
        )


def test_integrity_claim_boundary_does_not_overclaim_runtime_tape():
    result = build_warn_result()

    claim_boundary = result[
        "integrity"
    ]["claim_boundary"]

    assert (
        "Declared manifest order"
        in claim_boundary["proves"]
    )

    assert (
        "actual runtime execution path"
        in claim_boundary["does_not_prove"]
    )


def _build_failing_result(
    mode: str,
):
    result = v02.build_v02_result(
        SAMPLE,
        integrity_mode=mode,
    )

    manifest = deepcopy(
        result["integrity"]["manifest"]
    )

    manifest["events"][1][
        "payload"
    ]["row_count"] += 1

    audit = audit_manifest(manifest)

    assert audit["status"] == "fail"

    result["integrity"]["manifest"] = manifest
    result["integrity"]["audit"] = audit
    result["integrity"]["status"] = "fail"
    result["integrity"]["chain_head"] = audit[
        "recomputed_chain_head"
    ]

    return result


def test_warn_failure_writes_formal_and_diagnostic_outputs(
    monkeypatch,
    tmp_path,
):
    failing_result = _build_failing_result(
        "warn"
    )

    monkeypatch.setattr(
        v02,
        "build_v02_result",
        lambda *args, **kwargs: deepcopy(
            failing_result
        ),
    )

    markdown_path = tmp_path / "warn.md"
    json_path = tmp_path / "warn.json"

    exit_code = v02.main(
        [
            str(SAMPLE),
            "--integrity-mode",
            "warn",
            "--out",
            str(markdown_path),
            "--json-out",
            str(json_path),
        ]
    )

    diagnostic_markdown = (
        tmp_path / "warn.integrity.md"
    )
    diagnostic_json = (
        tmp_path / "warn.integrity.json"
    )

    assert exit_code == 1

    assert markdown_path.exists()
    assert json_path.exists()

    assert diagnostic_markdown.exists()
    assert diagnostic_json.exists()

    formal_report = json.loads(
        json_path.read_text(
            encoding="utf-8"
        )
    )

    diagnostic_report = json.loads(
        diagnostic_json.read_text(
            encoding="utf-8"
        )
    )

    assert (
        formal_report["integrity"]["mode"]
        == "warn"
    )
    assert (
        formal_report["integrity"]["status"]
        == "fail"
    )

    assert (
        diagnostic_report["schema_version"]
        == "salt-map-integrity-diagnostic-v1"
    )
    assert (
        diagnostic_report["integrity"]["status"]
        == "fail"
    )


def test_enforce_failure_rejects_formal_and_writes_diagnostics(
    monkeypatch,
    tmp_path,
):
    failing_result = _build_failing_result(
        "enforce"
    )

    monkeypatch.setattr(
        v02,
        "build_v02_result",
        lambda *args, **kwargs: deepcopy(
            failing_result
        ),
    )

    markdown_path = tmp_path / "enforce.md"
    json_path = tmp_path / "enforce.json"

    exit_code = v02.main(
        [
            str(SAMPLE),
            "--integrity-mode",
            "enforce",
            "--out",
            str(markdown_path),
            "--json-out",
            str(json_path),
        ]
    )

    diagnostic_markdown = (
        tmp_path / "enforce.integrity.md"
    )
    diagnostic_json = (
        tmp_path / "enforce.integrity.json"
    )

    assert exit_code == 2

    assert not markdown_path.exists()
    assert not json_path.exists()

    assert diagnostic_markdown.exists()
    assert diagnostic_json.exists()

    diagnostic_report = json.loads(
        diagnostic_json.read_text(
            encoding="utf-8"
        )
    )

    assert (
        diagnostic_report["schema_version"]
        == "salt-map-integrity-diagnostic-v1"
    )
    assert (
        diagnostic_report["integrity"]["mode"]
        == "enforce"
    )
    assert (
        diagnostic_report["integrity"]["status"]
        == "fail"
    )
