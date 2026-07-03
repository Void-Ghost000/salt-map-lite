from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path
from typing import Any

import salt_map_lite as core


VERSION = "0.1.1"

SEVERITY_SCORE = {"high": 3, "medium": 2, "low": 1}
SCORE_SEVERITY = {3: "high", 2: "medium", 1: "low"}

IDENTITY_RULES = {
    "NORMALIZED_DUPLICATE_KEY",
    "DUPLICATE_KEY_CANDIDATE",
    "LEADING_ZERO_KEY_RISK",
    "DIRTY_TEXT_VALUE",
    "COLUMN_TYPE_MIXING",
}

NUMERIC_RULES = {
    "NUMERIC_OUTLIER",
    "MAGNITUDE_ANOMALY",
    "DOMAIN_NEGATIVE_DENSITY",
    "DOMAIN_TEMPERATURE_RANGE",
    "DOMAIN_PERCENT_RANGE",
    "DOMAIN_HOURS_RANGE",
}

MISSING_ERROR_RULES = {
    "MISSING_VALUE",
    "EXCEL_ERROR_VALUE",
}

ARITHMETIC_RULES = {
    "ARITHMETIC_RELATION_MISMATCH",
}


def severity_max(values: list[str]) -> str:
    if not values:
        return "low"
    score = max(SEVERITY_SCORE.get(v, 1) for v in values)
    return SCORE_SEVERITY.get(score, "low")


def extract_normalized_from_why(why: str) -> str | None:
    match = re.search(r"`([^`]+)`", why)
    if match:
        return match.group(1)
    return None



def extract_related_rows_from_text(text: str) -> list[int]:
    rows: set[int] = set()

    for match in re.finditer(r"\brows?\s+([0-9][0-9,\s]*)", text, flags=re.IGNORECASE):
        for number_text in re.findall(r"\d+", match.group(1)):
            rows.add(int(number_text))

    return sorted(rows)


def normalized_value_for_finding(finding: dict[str, Any]) -> str | None:
    rule_id = finding.get("rule_id", "")
    value = str(finding.get("value", ""))
    why = str(finding.get("why", ""))

    if rule_id == "NORMALIZED_DUPLICATE_KEY":
        return extract_normalized_from_why(why)

    column = finding.get("column")
    if column and core.is_key_like_column(str(column)):
        return core.normalized_key_value(value)

    return None

def downstream_risk_for_finding(finding: dict[str, Any]) -> list[str]:
    rule_id = finding.get("rule_id", "")
    column = str(finding.get("column") or "")

    if column and core.is_key_like_column(column) and rule_id in IDENTITY_RULES:
        return [
            "lookup_mismatch",
            "join_key_collision",
            "dedup_error",
            "ai_pipeline_identity_split_or_merge",
        ]

    if rule_id in ARITHMETIC_RULES:
        return [
            "reporting_total_mismatch",
            "billing_or_financial_miscalculation",
            "downstream_metric_drift",
        ]

    if rule_id in NUMERIC_RULES:
        return [
            "aggregation_distortion",
            "model_feature_pollution",
            "business_or_scientific_metric_drift",
        ]

    if rule_id in MISSING_ERROR_RULES:
        return [
            "incomplete_record",
            "pipeline_failure",
            "silent_row_drop_or_formula_failure",
        ]

    if rule_id == "COLUMN_TYPE_MIXING":
        return [
            "type_casting_error",
            "filter_or_groupby_mismatch",
            "ai_ingestion_schema_drift",
        ]

    return ["general_data_quality_risk"]


def group_key_for_finding(finding: dict[str, Any]) -> tuple[str, str]:
    rule_id = finding.get("rule_id", "")
    column = str(finding.get("column") or "table")

    if column != "table" and core.is_key_like_column(column) and rule_id in IDENTITY_RULES:
        return ("identity_consistency", column)

    if rule_id in ARITHMETIC_RULES:
        return ("arithmetic_invariant", column)

    if rule_id in NUMERIC_RULES:
        return ("numeric_integrity", column)

    if rule_id in MISSING_ERROR_RULES:
        return ("missing_or_error_state", column)

    if rule_id == "COLUMN_TYPE_MIXING":
        return ("column_type_drift", column)

    return ("general_data_quality", column)


def group_title(group_type: str, column: str) -> str:
    if group_type == "identity_consistency":
        return f"Identity consistency risk in `{column}`"
    if group_type == "numeric_integrity":
        return f"Numeric integrity risk in `{column}`"
    if group_type == "missing_or_error_state":
        return f"Missing or error-state risk in `{column}`"
    if group_type == "arithmetic_invariant":
        return f"Arithmetic invariant mismatch around `{column}`"
    if group_type == "column_type_drift":
        return f"Column type drift in `{column}`"
    return f"General data quality risk in `{column}`"


def human_summary(group_type: str, column: str) -> str:
    if group_type == "identity_consistency":
        return (
            f"`{column}` appears to be an identity/key column. "
            "Inconsistent formatting can break exact lookup, join, deduplication, reporting, or AI ingestion."
        )
    if group_type == "numeric_integrity":
        return (
            f"`{column}` contains numeric values that may distort aggregation, reports, model features, or downstream metrics."
        )
    if group_type == "missing_or_error_state":
        return (
            f"`{column}` contains missing values or explicit spreadsheet error states that may break downstream processing."
        )
    if group_type == "arithmetic_invariant":
        return (
            "A simple arithmetic relationship appears inconsistent. Review row alignment, formulas, and pasted values."
        )
    if group_type == "column_type_drift":
        return (
            f"`{column}` mixes data types. This can cause schema drift, sort/filter mismatch, or downstream parsing errors."
        )
    return "This group contains general suspicious table-state findings."


def machine_action_hint(group_type: str) -> str:
    if group_type == "identity_consistency":
        return "normalize_key_column_before_lookup_join_or_ai_ingestion"
    if group_type == "numeric_integrity":
        return "review_numeric_outliers_units_and_domain_constraints"
    if group_type == "missing_or_error_state":
        return "resolve_missing_values_and_spreadsheet_errors_before_ingestion"
    if group_type == "arithmetic_invariant":
        return "verify_formula_or_row_alignment_before_reporting"
    if group_type == "column_type_drift":
        return "standardize_column_type_before_downstream_processing"
    return "review_group_before_downstream_use"



def build_finding_nodes(findings: list[dict[str, Any]]) -> list[dict[str, Any]]:
    nodes = []

    for idx, finding in enumerate(findings, start=1):
        finding_id = f"F{idx:04d}"
        raw_value = str(finding.get("value", ""))
        related_rows = extract_related_rows_from_text(str(finding.get("why", "")))

        row_number = finding.get("row_number")
        if row_number is not None:
            try:
                related_rows = sorted(set(related_rows + [int(row_number)]))
            except (TypeError, ValueError):
                related_rows = sorted(set(related_rows))

        node = {
            "finding_id": finding_id,
            "state_id": finding.get("location"),
            "row_number": finding.get("row_number"),
            "related_rows": related_rows,
            "column": finding.get("column"),
            "raw_value": raw_value,
            "normalized_value": normalized_value_for_finding(finding),
            "rule_id": finding.get("rule_id"),
            "severity": finding.get("severity"),
            "impact_level": finding.get("severity"),
            "downstream_risk": downstream_risk_for_finding(finding),
            "why": finding.get("why"),
            "possible_cause": finding.get("possible_cause"),
            "evidence_tier": finding.get("evidence_tier", "suspect_localization_only"),
        }
        nodes.append(node)

    return nodes


def build_root_cause_groups(finding_nodes: list[dict[str, Any]]) -> list[dict[str, Any]]:
    grouped: dict[tuple[str, str], list[dict[str, Any]]] = defaultdict(list)

    for node in finding_nodes:
        key = group_key_for_finding(
            {
                "rule_id": node.get("rule_id"),
                "column": node.get("column"),
                "severity": node.get("severity"),
                "location": node.get("state_id"),
                "value": node.get("raw_value"),
                "why": node.get("why"),
            }
        )
        grouped[key].append(node)

    groups = []
    group_index = 1

    for (group_type, column), children in grouped.items():
        severities = [str(child.get("severity", "low")) for child in children]

        row_set: set[int] = set()
        for child in children:
            if child.get("row_number") is not None:
                row_set.add(int(child["row_number"]))
            for related_row in child.get("related_rows", []):
                row_set.add(int(related_row))

        rows = sorted(row_set)

        columns = sorted(
            {
                str(child["column"])
                for child in children
                if child.get("column")
            }
        )

        all_risks = []
        for child in children:
            all_risks.extend(child.get("downstream_risk", []))

        risks = sorted(set(all_risks))
        severity = severity_max(severities)

        group = {
            "group_id": f"G{group_index:03d}",
            "group_type": group_type,
            "title": group_title(group_type, column),
            "severity": severity,
            "impact_level": severity,
            "affected_columns": columns,
            "affected_rows": rows,
            "child_finding_ids": [child["finding_id"] for child in children],
            "child_count": len(children),
            "downstream_risk": risks,
            "human_summary": human_summary(group_type, column),
            "machine_action_hint": machine_action_hint(group_type),
            "children": children,
        }
        groups.append(group)
        group_index += 1

    groups.sort(
        key=lambda g: (
            -SEVERITY_SCORE.get(g["severity"], 1),
            -int(g["child_count"]),
            g["group_type"],
            ",".join(g["affected_columns"]),
        )
    )

    for idx, group in enumerate(groups, start=1):
        group["group_id"] = f"G{idx:03d}"
        for child in group["children"]:
            child["group_id"] = group["group_id"]

    return groups

def escape_md(value: object) -> str:
    return str(value).replace("|", "\\|").replace("\n", "<br>")


def render_table(headers: list[str], rows: list[list[object]]) -> str:
    if not rows:
        return "_None._\n"

    lines = []
    lines.append("| " + " | ".join(escape_md(h) for h in headers) + " |")
    lines.append("| " + " | ".join("---" for _ in headers) + " |")
    for row in rows:
        lines.append("| " + " | ".join(escape_md(cell) for cell in row) + " |")
    return "\n".join(lines) + "\n"



def render_group_details(group: dict[str, Any]) -> str:
    child_rows = []

    for child in group["children"]:
        child_rows.append(
            [
                child["finding_id"],
                child["impact_level"],
                child["state_id"],
                child["rule_id"],
                child["raw_value"],
                child.get("normalized_value") or "",
                ", ".join(str(r) for r in child.get("related_rows", [])),
                ", ".join(child.get("downstream_risk", [])),
            ]
        )

    affected_rows = ", ".join(str(r) for r in group.get("affected_rows", [])) or "N/A"
    affected_columns = ", ".join(group.get("affected_columns", [])) or "N/A"
    risks = ", ".join(group.get("downstream_risk", [])) or "N/A"

    return f"""
<details open>
<summary>{group["severity"].upper()} | {group["title"]} | {group["child_count"]} findings</summary>

### Human summary

{group["human_summary"]}

### Machine action hint

`{group["machine_action_hint"]}`

### Affected scope

- Affected columns: `{affected_columns}`
- Affected rows: `{affected_rows}`
- Downstream risks: `{risks}`

### Child findings

{render_table(["id", "impact", "state_id", "rule", "raw_value", "normalized_value", "related_rows", "downstream_risk"], child_rows)}

</details>
"""


def render_flat_findings(finding_nodes: list[dict[str, Any]]) -> str:
    rows = []
    for node in finding_nodes:
        rows.append(
            [
                node.get("group_id", ""),
                node["finding_id"],
                node["severity"],
                node["state_id"],
                node["rule_id"],
                node["raw_value"],
                node.get("normalized_value") or "",
                ", ".join(str(r) for r in node.get("related_rows", [])),
                node["why"],
            ]
        )

    return render_table(
        ["group_id", "id", "severity", "state_id", "rule", "raw_value", "normalized_value", "related_rows", "why"],
        rows,
    )

def build_tree_result(input_path: Path) -> dict[str, Any]:
    base = core.analyze(input_path)
    finding_nodes = build_finding_nodes(base["findings"])
    groups = build_root_cause_groups(finding_nodes)

    return {
        "schema_version": "salt-map-lite-tree-v0.1a",
        "version": VERSION,
        "generated_at": datetime.now().isoformat(timespec="seconds"),
        "input_file": str(base["path"]),
        "encoding": base["encoding"],
        "delimiter": base["delimiter"],
        "row_count": len(base["rows"]),
        "column_count": len(base["columns"]),
        "finding_count": len(finding_nodes),
        "group_count": len(groups),
        "evidence_tier": "suspect_localization_only",
        "groups": groups,
        "findings": finding_nodes,
        "claim_boundary": {
            "safe_claim": "This report identifies suspicious rows, cells, columns, values, and grouped root-cause risks.",
            "unsafe_claim": "This report does not identify the original user action without before/after files or action logs.",
        },
    }


def generate_markdown(tree: dict[str, Any]) -> str:
    severity_counts = Counter(group["severity"] for group in tree["groups"])

    group_summary_rows = []
    for group in tree["groups"]:
        group_summary_rows.append(
            [
                group["group_id"],
                group["severity"],
                group["group_type"],
                group["title"],
                group["child_count"],
                ", ".join(group["affected_columns"]),
                ", ".join(str(r) for r in group["affected_rows"]),
                group["machine_action_hint"],
            ]
        )

    group_sections = "\n".join(render_group_details(group) for group in tree["groups"])

    return f"""# SALT-MAP Lite v0.1a Root-Cause Tree Report

## Summary

- Version: `{tree["version"]}`
- Schema: `{tree["schema_version"]}`
- Generated at: `{tree["generated_at"]}`
- Input file: `{tree["input_file"]}`
- Encoding: `{tree["encoding"]}`
- Delimiter: `{tree["delimiter"]}`
- Rows scanned: `{tree["row_count"]}`
- Columns scanned: `{tree["column_count"]}`
- Root-cause groups: `{tree["group_count"]}`
- Leaf findings: `{tree["finding_count"]}`
- High groups: `{severity_counts.get("high", 0)}`
- Medium groups: `{severity_counts.get("medium", 0)}`
- Low groups: `{severity_counts.get("low", 0)}`
- Evidence tier: `{tree["evidence_tier"]}`

## Root-Cause Group Summary

{render_table(["group_id", "severity", "group_type", "title", "child_count", "columns", "rows", "machine_action_hint"], group_summary_rows)}

## Root-Cause Tree

{group_sections}

## Flat Findings Appendix

{render_flat_findings(tree["findings"])}

## Claim Boundary

This report identifies suspicious rows, cells, columns, values, and grouped root-cause risks.

It does not identify the original user action because no before or after file and no action log was provided.

## Missing Evidence

- No before or after file.
- No action log.
- No spreadsheet formula dependency graph.
- No workbook-level calculation state.
- No human-confirmed business rule file.

## Interpretation

Use this report as a triage map, not as final proof.

For humans, read the root-cause group summary first.

For machines, consume the JSON full tree instead of relying on the Markdown summary alone.
"""


def parse_args(argv: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="SALT-MAP Lite v0.1a: grouped root-cause tree report for CSV suspicious states."
    )
    parser.add_argument("input", help="Path to input CSV file.")
    parser.add_argument("--out", default="reports/tree_report.md", help="Path to output Markdown report.")
    parser.add_argument("--json-out", default=None, help="Optional path to output JSON full tree.")
    return parser.parse_args(argv)


def main(argv: list[str]) -> int:
    args = parse_args(argv)

    try:
        tree = build_tree_result(Path(args.input))

        out_path = Path(args.out)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(generate_markdown(tree), encoding="utf-8")

        json_path = args.json_out
        if json_path is None:
            json_path = str(out_path.with_suffix(".json"))

        json_output_path = Path(json_path)
        json_output_path.parent.mkdir(parents=True, exist_ok=True)
        json_output_path.write_text(
            json.dumps(tree, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )

        print("SALT-MAP Lite v0.1a ROOT-CAUSE TREE PASS")
        print(f"Input: {args.input}")
        print(f"Markdown: {out_path}")
        print(f"JSON: {json_output_path}")
        print(f"Groups: {tree['group_count']}")
        print(f"Findings: {tree['finding_count']}")
        return 0

    except Exception as exc:
        print("SALT-MAP Lite v0.1 FAIL-LOUD", file=sys.stderr)
        print(f"Error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
