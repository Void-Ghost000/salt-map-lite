from __future__ import annotations

from copy import deepcopy
from pathlib import Path

import pytest

import salt_map_lite_v02 as v02


ROOT = Path(__file__).resolve().parents[1]

EMPLOYEE_SAMPLE = (
    ROOT
    / "sample_data"
    / "bad_employee_lookup.csv"
)

LOOKUP_PROFILE = (
    ROOT
    / "profiles"
    / "lookup_join.json"
)


def test_default_profile_flow_builds_valid_v02_tree():
    result = v02.build_v02_result(
        EMPLOYEE_SAMPLE
    )

    assert (
        result["schema_version"]
        == "salt-map-lite-v0.2"
    )
    assert (
        result["version"]
        == "0.2.0-alpha.1"
    )
    assert (
        result["profile"]["name"]
        == "default"
    )
    assert result["finding_count"] == 12
    assert result["group_count"] >= 1

    v02.validate_evidence_tree(result)


def test_raw_and_canonical_evidence_preserve_whitespace_and_leading_zero():
    result = v02.build_v02_result(
        EMPLOYEE_SAMPLE
    )

    dirty = next(
        finding
        for finding in result["findings"]
        if (
            finding["rule_id"]
            == "DIRTY_TEXT_VALUE"
            and finding["raw_value"] == "123 "
        )
    )

    leading_zero = next(
        finding
        for finding in result["findings"]
        if (
            finding["rule_id"]
            == "LEADING_ZERO_KEY_RISK"
            and finding["raw_value"] == "00123"
        )
    )

    assert dirty["canonical_value"] == "123"
    assert dirty["raw_value_hash"].startswith(
        "raw-value:sha256:"
    )
    assert dirty[
        "canonical_value_hash"
    ].startswith(
        "canonical-value:sha256:"
    )

    assert (
        leading_zero["canonical_value"]
        == "00123"
    )
    assert (
        leading_zero["semantic_type"]
        == "identifier"
    )


def test_stable_machine_ids_repeat_across_runs():
    first = v02.build_v02_result(
        EMPLOYEE_SAMPLE
    )
    second = v02.build_v02_result(
        EMPLOYEE_SAMPLE
    )

    assert [
        item["finding_id"]
        for item in first["findings"]
    ] == [
        item["finding_id"]
        for item in second["findings"]
    ]

    assert [
        item["group_id"]
        for item in first["groups"]
    ] == [
        item["group_id"]
        for item in second["groups"]
    ]


def test_profile_context_changes_cthc_hash():
    default = v02.build_v02_result(
        EMPLOYEE_SAMPLE
    )

    lookup = v02.build_v02_result(
        EMPLOYEE_SAMPLE,
        profile_path=LOOKUP_PROFILE,
    )

    key = (
        "LEADING_ZERO_KEY_RISK",
        2,
        "employee_id",
    )

    def find_by_key(result):
        return next(
            finding
            for finding in result["findings"]
            if (
                finding["rule_id"],
                finding["row_number"],
                finding["column"],
            )
            == key
        )

    default_finding = find_by_key(default)
    lookup_finding = find_by_key(lookup)

    assert (
        default["profile_hash"]
        != lookup["profile_hash"]
    )
    assert (
        default_finding["cthc_hash"]
        != lookup_finding["cthc_hash"]
    )
    assert (
        lookup_finding["semantic_source"]
        == "user_override"
    )
    assert (
        lookup_finding["severity"]
        == "high"
    )


def test_duplicate_group_child_reference_fails_loud():
    result = v02.build_v02_result(
        EMPLOYEE_SAMPLE
    )
    broken = deepcopy(result)
    group = broken["groups"][0]

    group["child_finding_refs"].append(
        group["child_finding_refs"][0]
    )
    group["child_finding_ids"].append(
        group["child_finding_ids"][0]
    )
    group["child_count"] += 1

    with pytest.raises(
        v02.EvidenceTreeError,
        match="EVIDENCE_CHILD_DUPLICATE",
    ):
        v02.validate_evidence_tree(broken)


def test_missing_group_child_reference_fails_loud():
    result = v02.build_v02_result(
        EMPLOYEE_SAMPLE
    )
    broken = deepcopy(result)

    broken["groups"][0][
        "child_finding_ids"
    ][0] = "finding:sha256:missing"

    with pytest.raises(
        v02.EvidenceTreeError,
        match="EVIDENCE_CHILD_NOT_FOUND",
    ):
        v02.validate_evidence_tree(broken)


def test_markdown_is_decision_first_and_resolves_group_refs():
    result = v02.build_v02_result(
        EMPLOYEE_SAMPLE
    )
    markdown = v02.generate_markdown(result)

    assert markdown.index(
        "## What to inspect first"
    ) < markdown.index(
        "## Summary"
    )

    for group in result["groups"]:
        assert group["group_ref"] in markdown
        assert group["child_count"] == len(
            group["child_finding_refs"]
        )
        assert group["child_count"] == len(
            group["child_finding_ids"]
        )
