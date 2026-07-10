from __future__ import annotations

import argparse
import json
import sys
from collections import Counter, defaultdict
from copy import deepcopy
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import salt_map_lite as core
import salt_map_lite_tree as legacy_tree
from salt_map_hashing import (
    hash_file,
    normalize_token,
    sha256_json,
    sha256_text,
)
from salt_map_profile import (
    build_cthc_code,
    canonicalize_value,
    cthc_hash as make_cthc_hash,
    load_profile,
    profile_hash as make_profile_hash,
    resolve_column_profile,
)
from salt_map_integrity import (
    build_integrity_bundle,
    integrity_diagnostic_payload,
    integrity_exit_code,
    render_integrity_diagnostic_markdown,
    resolve_integrity_mode,
    should_write_formal_outputs,
)


VERSION = "0.2.0-alpha.1"
SCHEMA_VERSION = "salt-map-lite-v0.2"
DETECTOR_VERSION = "salt-map-detectors-v0.1a"

SEVERITY_SCORE = {
    "high": 3,
    "medium": 2,
    "low": 1,
}


class EvidenceTreeError(ValueError):
    def __init__(self, code: str, message: str) -> None:
        self.code = code
        super().__init__(f"{code}: {message}")


def _normalization_version(profile: dict[str, Any]) -> str:
    version = normalize_token(profile["profile"]["version"]) or "1"
    return f"normalization_v{version}"


def _column_semantics(
    columns: list[str],
    rows: list[dict[str, str]],
    profile: dict[str, Any],
) -> dict[str, dict[str, Any]]:
    return {
        column: resolve_column_profile(
            column,
            [row.get(column, "") for row in rows],
            profile,
        )
        for column in columns
    }


def _unknown_semantics(
    profile: dict[str, Any],
) -> dict[str, Any]:
    return {
        "column": None,
        "inferred_type": "unknown",
        "semantic_type": "unknown",
        "semantic_source": "default_unknown",
        "inference_confidence": 0.0,
        "inference_reasons": ["finding_has_no_column"],
        "normalization": deepcopy(
            profile["semantic_defaults"]["unknown"]
        ),
        "severity_overrides": {},
    }


def _rule_family(
    finding: dict[str, Any],
    semantic_type: str,
) -> str:
    rule_id = str(finding.get("rule_id") or "")

    if (
        semantic_type == "identifier"
        and rule_id in legacy_tree.IDENTITY_RULES
    ):
        return "identity_consistency"

    return legacy_tree.group_key_for_finding(finding)[0]


def _downstream_risk(
    finding: dict[str, Any],
    semantic_type: str,
) -> list[str]:
    rule_id = str(finding.get("rule_id") or "")

    if (
        semantic_type == "identifier"
        and rule_id in legacy_tree.IDENTITY_RULES
    ):
        return [
            "lookup_mismatch",
            "join_key_collision",
            "dedup_error",
            "ai_pipeline_identity_split_or_merge",
        ]

    return legacy_tree.downstream_risk_for_finding(finding)


def _build_finding_nodes(
    base_findings: list[dict[str, Any]],
    column_semantics: dict[str, dict[str, Any]],
    profile: dict[str, Any],
    profile_hash: str,
) -> list[dict[str, Any]]:
    nodes: list[dict[str, Any]] = []
    normalization_version = _normalization_version(profile)

    for finding in base_findings:
        column = finding.get("column")

        if (
            column is not None
            and str(column) in column_semantics
        ):
            semantics = column_semantics[str(column)]
        else:
            semantics = _unknown_semantics(profile)

        semantic_type = str(semantics["semantic_type"])
        semantic_source = str(semantics["semantic_source"])
        rule_id = str(
            finding.get("rule_id") or "UNKNOWN_RULE"
        )
        rule_family = _rule_family(
            finding,
            semantic_type,
        )

        raw_value = str(
            finding.get(
                "raw_value",
                finding.get("value", ""),
            )
        )

        canonical_value = canonicalize_value(
            raw_value,
            semantic_type,
            semantics["normalization"],
        )

        raw_value_hash = sha256_text(
            raw_value,
            "raw-value",
        )
        canonical_value_hash = sha256_text(
            canonical_value,
            "canonical-value",
        )

        cthc_code = build_cthc_code(
            profile,
            semantic_type,
            rule_family,
            normalization_version,
        )
        cthc_digest = make_cthc_hash(cthc_code)

        severity = str(
            semantics
            .get("severity_overrides", {})
            .get(
                rule_id,
                finding.get("severity", "low"),
            )
        )

        if severity not in SEVERITY_SCORE:
            raise EvidenceTreeError(
                "INVALID_SEVERITY_OVERRIDE",
                (
                    f"Column {column!r}, "
                    f"rule {rule_id!r}, "
                    f"severity {severity!r}."
                ),
            )

        related_rows = (
            legacy_tree.extract_related_rows_from_text(
                str(finding.get("why", ""))
            )
        )

        row_number = finding.get("row_number")
        if row_number is not None:
            related_rows = sorted(
                {*related_rows, int(row_number)}
            )

        identity_payload = {
            "schema": "salt-map-finding-id-v1",
            "detector_version": DETECTOR_VERSION,
            "profile_hash": profile_hash,
            "rule_id": rule_id,
            "rule_family": rule_family,
            "state_id": finding.get("location"),
            "row_number": row_number,
            "column": column,
            "semantic_type": semantic_type,
            "raw_value_hash": raw_value_hash,
            "canonical_value_hash": (
                canonical_value_hash
            ),
            "cthc_hash": cthc_digest,
        }

        node = {
            "finding_ref": "",
            "finding_id": sha256_json(
                identity_payload,
                "finding",
            ),
            "group_ref": "",
            "group_id": "",
            "state_id": finding.get("location"),
            "row_number": row_number,
            "related_rows": related_rows,
            "column": column,
            "display_value": finding.get(
                "value",
                core.visible(raw_value),
            ),
            "raw_value": raw_value,
            "canonical_value": canonical_value,
            "raw_value_hash": raw_value_hash,
            "canonical_value_hash": (
                canonical_value_hash
            ),
            "normalization_profile": {
                "profile_name": (
                    profile["profile"]["name"]
                ),
                "profile_hash": profile_hash,
                "version": normalization_version,
                "rules": deepcopy(
                    semantics["normalization"]
                ),
            },
            "inferred_type": (
                semantics["inferred_type"]
            ),
            "semantic_type": semantic_type,
            "semantic_source": semantic_source,
            "inference_confidence": (
                semantics["inference_confidence"]
            ),
            "inference_reasons": list(
                semantics["inference_reasons"]
            ),
            "rule_id": rule_id,
            "rule_family": rule_family,
            "severity": severity,
            "score": SEVERITY_SCORE[severity],
            "impact_level": severity,
            "cthc_code": cthc_code,
            "cthc_hash": cthc_digest,
            "downstream_risk": _downstream_risk(
                finding,
                semantic_type,
            ),
            "why": finding.get("why"),
            "possible_cause": finding.get(
                "possible_cause"
            ),
            "evidence_tier": finding.get(
                "evidence_tier",
                "suspect_localization_only",
            ),
        }

        nodes.append(node)

    nodes.sort(
        key=lambda node: (
            -int(node["score"]),
            str(node["rule_id"]),
            str(node["state_id"]),
            str(node["finding_id"]),
        )
    )

    for index, node in enumerate(
        nodes,
        start=1,
    ):
        node["finding_ref"] = f"F{index:04d}"

    return nodes


def _inspect_next(
    group_type: str,
    columns: list[str],
) -> str:
    column_text = (
        ", ".join(columns)
        or "the affected table scope"
    )

    if group_type == "identity_consistency":
        return (
            "Compare raw and canonical values in "
            f"{column_text} before lookup, join, "
            "deduplication, or AI ingestion."
        )

    if group_type == "numeric_integrity":
        return (
            "Verify units, decimal placement, and "
            f"source records for {column_text}."
        )

    if group_type == "missing_or_error_state":
        return (
            "Trace missing values or spreadsheet "
            f"errors in {column_text} back to the "
            "source export or formula."
        )

    if group_type == "arithmetic_invariant":
        return (
            "Recalculate the affected row from "
            "source quantity, price, and total fields."
        )

    if group_type == "column_type_drift":
        return (
            "Confirm one intended data type for "
            f"{column_text} before downstream processing."
        )

    return (
        "Review the cited leaf findings for "
        f"{column_text} before downstream use."
    )


def _build_groups(
    findings: list[dict[str, Any]],
    profile_hash: str,
) -> list[dict[str, Any]]:
    buckets: dict[
        tuple[str, str],
        list[dict[str, Any]],
    ] = defaultdict(list)

    for finding in findings:
        key = (
            str(finding["rule_family"]),
            str(finding.get("column") or "table"),
        )
        buckets[key].append(finding)

    groups: list[dict[str, Any]] = []

    for (
        group_type,
        column,
    ), children in buckets.items():
        children = sorted(
            children,
            key=lambda child: (
                str(child["finding_ref"]),
                str(child["finding_id"]),
            ),
        )

        affected_rows = sorted(
            {
                int(row)
                for child in children
                for row in child.get(
                    "related_rows",
                    [],
                )
            }
        )

        affected_columns = sorted(
            {
                str(child["column"])
                for child in children
                if child.get("column") is not None
            }
        )

        downstream_risk = sorted(
            {
                risk
                for child in children
                for risk in child.get(
                    "downstream_risk",
                    [],
                )
            }
        )

        supporting_values = list(
            dict.fromkeys(
                str(child["raw_value"])
                for child in children
            )
        )[:5]

        severity = legacy_tree.severity_max(
            [
                str(child["severity"])
                for child in children
            ]
        )

        child_ids = [
            str(child["finding_id"])
            for child in children
        ]

        group_payload = {
            "schema": "salt-map-group-id-v1",
            "profile_hash": profile_hash,
            "group_type": group_type,
            "affected_columns": affected_columns,
            "child_finding_ids": sorted(child_ids),
        }

        group_id = sha256_json(
            group_payload,
            "group",
        )

        groups.append(
            {
                "group_ref": "",
                "group_id": group_id,
                "group_type": group_type,
                "title": legacy_tree.group_title(
                    group_type,
                    column,
                ),
                "severity": severity,
                "impact_level": severity,
                "affected_columns": (
                    affected_columns
                ),
                "affected_rows": affected_rows,
                "supporting_values": (
                    supporting_values
                ),
                "child_finding_refs": [
                    str(child["finding_ref"])
                    for child in children
                ],
                "child_finding_ids": child_ids,
                "child_count": len(children),
                "downstream_risk": downstream_risk,
                "human_summary": (
                    legacy_tree.human_summary(
                        group_type,
                        column,
                    )
                ),
                "machine_action_hint": (
                    legacy_tree.machine_action_hint(
                        group_type
                    )
                ),
                "what_to_inspect_next": (
                    _inspect_next(
                        group_type,
                        affected_columns,
                    )
                ),
            }
        )

    groups.sort(
        key=lambda group: (
            -SEVERITY_SCORE[
                str(group["severity"])
            ],
            -int(group["child_count"]),
            str(group["group_type"]),
            ",".join(
                group["affected_columns"]
            ),
            str(group["group_id"]),
        )
    )

    finding_by_id = {
        str(finding["finding_id"]): finding
        for finding in findings
    }

    for index, group in enumerate(
        groups,
        start=1,
    ):
        group_ref = f"G{index:03d}"
        group["group_ref"] = group_ref

        for finding_id in (
            group["child_finding_ids"]
        ):
            child = finding_by_id[finding_id]
            child["group_ref"] = group_ref
            child["group_id"] = group["group_id"]

    return groups


def validate_evidence_tree(
    tree: dict[str, Any],
) -> None:
    findings = tree.get("findings")
    groups = tree.get("groups")

    if (
        not isinstance(findings, list)
        or not isinstance(groups, list)
    ):
        raise EvidenceTreeError(
            "EVIDENCE_TREE_INVALID",
            "findings and groups must both be lists.",
        )

    finding_refs = [
        str(finding.get("finding_ref", ""))
        for finding in findings
    ]
    finding_ids = [
        str(finding.get("finding_id", ""))
        for finding in findings
    ]
    group_refs = [
        str(group.get("group_ref", ""))
        for group in groups
    ]
    group_ids = [
        str(group.get("group_id", ""))
        for group in groups
    ]

    for label, values in (
        ("finding_ref", finding_refs),
        ("finding_id", finding_ids),
        ("group_ref", group_refs),
        ("group_id", group_ids),
    ):
        if any(not value for value in values):
            raise EvidenceTreeError(
                "EVIDENCE_REFERENCE_EMPTY",
                f"{label} contains an empty value.",
            )

        if len(values) != len(set(values)):
            raise EvidenceTreeError(
                "EVIDENCE_REFERENCE_DUPLICATE",
                f"Duplicate {label} detected.",
            )

    finding_by_ref = {
        str(finding["finding_ref"]): finding
        for finding in findings
    }
    finding_by_id = {
        str(finding["finding_id"]): finding
        for finding in findings
    }
    group_by_ref = {
        str(group["group_ref"]): group
        for group in groups
    }
    group_by_id = {
        str(group["group_id"]): group
        for group in groups
    }

    membership_count: Counter[str] = Counter()

    for group in groups:
        child_refs = list(
            group.get(
                "child_finding_refs",
                [],
            )
        )
        child_ids = list(
            group.get(
                "child_finding_ids",
                [],
            )
        )
        child_count = group.get("child_count")

        if not child_refs or not child_ids:
            raise EvidenceTreeError(
                "EVIDENCE_GROUP_EMPTY",
                (
                    f"Group {group['group_ref']} "
                    "has no leaf evidence."
                ),
            )

        if len(child_refs) != len(
            set(child_refs)
        ):
            raise EvidenceTreeError(
                "EVIDENCE_CHILD_DUPLICATE",
                (
                    f"Group {group['group_ref']} "
                    "duplicates child refs."
                ),
            )

        if len(child_ids) != len(
            set(child_ids)
        ):
            raise EvidenceTreeError(
                "EVIDENCE_CHILD_DUPLICATE",
                (
                    f"Group {group['group_ref']} "
                    "duplicates child IDs."
                ),
            )

        if (
            child_count != len(child_refs)
            or child_count != len(child_ids)
        ):
            raise EvidenceTreeError(
                "EVIDENCE_CHILD_COUNT_MISMATCH",
                (
                    f"Group {group['group_ref']} "
                    "child_count does not match "
                    "references."
                ),
            )

        for child_ref, child_id in zip(
            child_refs,
            child_ids,
        ):
            if (
                child_ref not in finding_by_ref
                or child_id not in finding_by_id
            ):
                raise EvidenceTreeError(
                    "EVIDENCE_CHILD_NOT_FOUND",
                    (
                        f"Group {group['group_ref']} "
                        "references a missing finding."
                    ),
                )

            child_from_ref = (
                finding_by_ref[child_ref]
            )
            child_from_id = (
                finding_by_id[child_id]
            )

            if child_from_ref is not child_from_id:
                raise EvidenceTreeError(
                    "EVIDENCE_REFERENCE_MISMATCH",
                    (
                        f"Group {group['group_ref']} "
                        "pairs the wrong ref and ID."
                    ),
                )

            if (
                child_from_ref.get("group_ref")
                != group["group_ref"]
                or child_from_ref.get("group_id")
                != group["group_id"]
            ):
                raise EvidenceTreeError(
                    "EVIDENCE_BACK_REFERENCE_MISMATCH",
                    (
                        f"Finding {child_ref} does "
                        "not point back to its group."
                    ),
                )

            membership_count[child_ref] += 1

    for finding in findings:
        finding_ref = str(
            finding["finding_ref"]
        )

        if membership_count[finding_ref] != 1:
            raise EvidenceTreeError(
                "EVIDENCE_MEMBERSHIP_INVALID",
                (
                    f"Finding {finding_ref} must "
                    "belong to exactly one group."
                ),
            )

        if (
            str(finding.get("group_ref", ""))
            not in group_by_ref
            or str(finding.get("group_id", ""))
            not in group_by_id
        ):
            raise EvidenceTreeError(
                "EVIDENCE_GROUP_NOT_FOUND",
                (
                    f"Finding {finding_ref} "
                    "references a missing group."
                ),
            )


def build_v02_result(
    input_path: Path,
    profile_path: str | Path | None = None,
    integrity_mode: str | None = None,
) -> dict[str, Any]:
    input_path = Path(input_path)

    profile = load_profile(profile_path)
    profile_digest = make_profile_hash(
        profile
    )

    base = core.analyze(input_path)

    semantics = _column_semantics(
        base["columns"],
        base["rows"],
        profile,
    )

    findings = _build_finding_nodes(
        base["findings"],
        semantics,
        profile,
        profile_digest,
    )

    groups = _build_groups(
        findings,
        profile_digest,
    )

    generated_at = datetime.now(
        timezone.utc
    ).isoformat(timespec="microseconds")

    input_digest = hash_file(
        input_path,
        "file",
    )

    result = {
        "schema_version": SCHEMA_VERSION,
        "version": VERSION,
        "detector_version": DETECTOR_VERSION,
        "generated_at": generated_at,
        "run_id": f"run:{generated_at}",
        "input_file": str(input_path),
        "input_file_hash": input_digest,
        "encoding": base["encoding"],
        "delimiter": base["delimiter"],
        "row_count": len(base["rows"]),
        "column_count": len(base["columns"]),
        "finding_count": len(findings),
        "group_count": len(groups),
        "profile": deepcopy(
            profile["profile"]
        ),
        "profile_hash": profile_digest,
        "profile_source": (
            str(Path(profile_path))
            if profile_path is not None
            else "profiles/default.json"
        ),
        "column_semantics": semantics,
        "evidence_tier": (
            "suspect_localization_only"
        ),
        "groups": groups,
        "findings": findings,
        "claim_boundary": {
            "safe_claim": (
                "This report identifies suspicious "
                "rows, cells, columns, values, and "
                "evidence-linked risk groups."
            ),
            "unsafe_claim": (
                "This report does not identify the "
                "original user action or prove "
                "causality without before/after "
                "files or action logs."
            ),
        },
    }

    validate_evidence_tree(result)

    resolved_integrity_mode = resolve_integrity_mode(
        profile,
        integrity_mode,
    )

    result["integrity"] = build_integrity_bundle(
        result,
        resolved_integrity_mode,
    )

    return result


def _md(value: object) -> str:
    return (
        str(value)
        .replace("|", "\\|")
        .replace("\n", "<br>")
    )


def _decision_sections(
    groups: list[dict[str, Any]],
) -> str:
    if not groups:
        return (
            "_No suspicious groups were generated._"
        )

    sections: list[str] = []

    for group in groups[:10]:
        rows = (
            ", ".join(
                str(row)
                for row in group["affected_rows"]
            )
            or "N/A"
        )

        values = (
            ", ".join(
                f"`{core.visible(str(value), 50)}`"
                for value in (
                    group["supporting_values"][:3]
                )
            )
            or "N/A"
        )

        risks = (
            ", ".join(
                group["downstream_risk"]
            )
            or "general data quality risk"
        )

        sections.append(
            f"""### {group['group_ref']} — {str(group['severity']).upper()} — {group['title']}

- **What looks wrong:** {group['human_summary']}
- **Why it may matter:** {_md(risks)}
- **Supporting rows or values:** rows `{rows}`; values {values}
- **What to inspect next:** {group['what_to_inspect_next']}
- **Evidence group:** `{group['group_ref']}`
"""
        )

    return "\n".join(sections)


def generate_markdown(
    tree: dict[str, Any],
) -> str:
    validate_evidence_tree(tree)

    severity_counts = Counter(
        group["severity"]
        for group in tree["groups"]
    )

    group_rows = [
        [
            group["group_ref"],
            group["severity"],
            group["group_type"],
            group["child_count"],
            ", ".join(
                group["affected_columns"]
            ),
            ", ".join(
                str(row)
                for row in (
                    group["affected_rows"]
                )
            ),
        ]
        for group in tree["groups"]
    ]

    finding_rows = [
        [
            finding["finding_ref"],
            finding["group_ref"],
            finding["severity"],
            finding["state_id"],
            finding["rule_id"],
            finding["semantic_type"],
            finding["semantic_source"],
            finding["display_value"],
            finding["canonical_value"],
        ]
        for finding in tree["findings"]
    ]

    return f"""# SALT-MAP Lite v0.2 Evidence Report

## What to inspect first

{_decision_sections(tree['groups'])}

## Summary

- Version: `{tree['version']}`
- Schema: `{tree['schema_version']}`
- Input file: `{tree['input_file']}`
- Rows scanned: `{tree['row_count']}`
- Columns scanned: `{tree['column_count']}`
- Evidence groups: `{tree['group_count']}`
- Leaf findings: `{tree['finding_count']}`
- High groups: `{severity_counts.get('high', 0)}`
- Medium groups: `{severity_counts.get('medium', 0)}`
- Low groups: `{severity_counts.get('low', 0)}`
- Active profile: `{tree['profile']['name']}`

## Evidence Group Index

{legacy_tree.render_table(
    [
        'group_ref',
        'severity',
        'group_type',
        'child_count',
        'columns',
        'rows',
    ],
    group_rows,
)}

## Leaf Evidence

{legacy_tree.render_table(
    [
        'finding_ref',
        'group_ref',
        'severity',
        'state_id',
        'rule',
        'semantic_type',
        'semantic_source',
        'raw/display',
        'canonical',
    ],
    finding_rows,
)}

## Audit Metadata

- Input file hash: `{tree['input_file_hash']}`
- Profile hash: `{tree['profile_hash']}`
- Detector version: `{tree['detector_version']}`
- Generated at: `{tree['generated_at']}`
- Run ID: `{tree['run_id']}`
- Integrity mode: `{tree['integrity']['mode']}`
- Integrity status: `{tree['integrity']['status']}`
- Integrity chain head: `{tree['integrity'].get('chain_head') or 'N/A'}`

Machine IDs, raw/canonical value hashes, CTHC codes, CTHC hashes, and integrity events are retained in the JSON report.

## Claim Boundary

{tree['claim_boundary']['safe_claim']}

{tree['claim_boundary']['unsafe_claim']}

Use this report as a triage map, not as final proof.
"""


def parse_args(
    argv: list[str],
) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description=(
            "SALT-MAP Lite v0.2: "
            "profile-aware evidence-addressable "
            "CSV triage."
        )
    )

    parser.add_argument(
        "input",
        help="Path to input CSV file.",
    )
    parser.add_argument(
        "--profile",
        default=None,
        help=(
            "Optional semantic profile JSON. "
            "Defaults to profiles/default.json."
        ),
    )
    parser.add_argument(
        "--out",
        default="reports/v02_report.md",
        help="Path to output Markdown report.",
    )
    parser.add_argument(
        "--json-out",
        default=None,
        help=(
            "Optional path to output the full "
            "JSON evidence tree."
        ),
    )
    parser.add_argument(
        "--integrity-mode",
        choices=["off", "warn", "enforce"],
        default=None,
        help=(
            "Integrity gate mode. Defaults to the "
            "active profile setting."
        ),
    )

    return parser.parse_args(argv)


def main(argv: list[str]) -> int:
    args = parse_args(argv)

    try:
        result = build_v02_result(
            Path(args.input),
            profile_path=args.profile,
            integrity_mode=args.integrity_mode,
        )

        markdown_path = Path(args.out)

        json_path = (
            Path(args.json_out)
            if args.json_out is not None
            else markdown_path.with_suffix(
                ".json"
            )
        )

        bundle = result["integrity"]

        exit_code = integrity_exit_code(
            bundle["mode"],
            bundle["status"],
        )

        formal_allowed = should_write_formal_outputs(
            bundle["mode"],
            bundle["status"],
        )

        if formal_allowed:
            markdown_path.parent.mkdir(
                parents=True,
                exist_ok=True,
            )
            markdown_path.write_text(
                generate_markdown(result),
                encoding="utf-8",
            )

            json_path.parent.mkdir(
                parents=True,
                exist_ok=True,
            )
            json_path.write_text(
                json.dumps(
                    result,
                    ensure_ascii=False,
                    indent=2,
                    sort_keys=True,
                    allow_nan=False,
                ),
                encoding="utf-8",
            )

        diagnostic_markdown_path = markdown_path.with_name(
            markdown_path.stem
            + ".integrity.md"
        )

        diagnostic_json_path = json_path.with_name(
            json_path.stem
            + ".integrity.json"
        )

        if bundle["status"] == "fail":
            diagnostic_markdown_path.parent.mkdir(
                parents=True,
                exist_ok=True,
            )
            diagnostic_markdown_path.write_text(
                render_integrity_diagnostic_markdown(
                    result
                ),
                encoding="utf-8",
            )

            diagnostic_json_path.parent.mkdir(
                parents=True,
                exist_ok=True,
            )
            diagnostic_json_path.write_text(
                json.dumps(
                    integrity_diagnostic_payload(
                        result
                    ),
                    ensure_ascii=False,
                    indent=2,
                    sort_keys=True,
                    allow_nan=False,
                ),
                encoding="utf-8",
            )

        if exit_code == 0:
            print(
                "SALT-MAP Lite v0.2 "
                "PROFILE/EVIDENCE PASS"
            )
        else:
            print(
                "SALT-MAP Lite v0.2 "
                "INTEGRITY FAILURE",
                file=sys.stderr,
            )

        print(f"Input: {args.input}")
        print(
            f"Profile: "
            f"{result['profile']['name']}"
        )
        print(
            f"Profile hash: "
            f"{result['profile_hash']}"
        )
        print(
            f"Integrity mode: "
            f"{bundle['mode']}"
        )
        print(
            f"Integrity status: "
            f"{bundle['status']}"
        )
        print(
            f"Integrity chain: "
            f"{bundle.get('chain_head') or 'N/A'}"
        )

        if formal_allowed:
            print(f"Markdown: {markdown_path}")
            print(f"JSON: {json_path}")
        else:
            print(
                "Formal outputs: REJECTED "
                "by enforce mode"
            )

        if bundle["status"] == "fail":
            print(
                f"Integrity diagnostic Markdown: "
                f"{diagnostic_markdown_path}"
            )
            print(
                f"Integrity diagnostic JSON: "
                f"{diagnostic_json_path}"
            )

        print(
            f"Groups: "
            f"{result['group_count']}"
        )
        print(
            f"Findings: "
            f"{result['finding_count']}"
        )

        return exit_code

    except Exception as exc:
        print(
            "SALT-MAP Lite v0.2 FAIL-LOUD",
            file=sys.stderr,
        )
        print(
            f"Error: {exc}",
            file=sys.stderr,
        )
        return 2


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
