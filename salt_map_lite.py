from __future__ import annotations

import argparse
import csv
import io
import math
import re
import statistics
import sys
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path

VERSION = "0.0.0"

EMPTY_MARKERS = {"", "na", "n/a", "null", "none", "nan", "-", "--"}
EXCEL_ERROR_VALUES = {
    "#VALUE!", "#N/A", "#REF!", "#DIV/0!", "#NAME?",
    "#NUM!", "#NULL!", "#SPILL!", "#CALC!"
}
KEY_HINTS = (
    "id", "key", "code", "sku", "invoice", "employee",
    "sample", "account", "serial", "zip"
)
SEVERITY_SCORE = {"high": 3, "medium": 2, "low": 1}


def read_text_with_fallback(path: Path) -> tuple[str, str]:
    for encoding in ["utf-8-sig", "utf-8", "cp950", "big5", "latin-1"]:
        try:
            return path.read_text(encoding=encoding), encoding
        except UnicodeDecodeError:
            continue
    raise RuntimeError(f"Unable to decode file: {path}")


def load_csv(path: Path) -> tuple[list[str], list[dict[str, str]], str, str]:
    if not path.exists():
        raise FileNotFoundError(f"Input file does not exist: {path}")

    text, encoding = read_text_with_fallback(path)
    if not text.strip():
        raise ValueError(f"Input file is empty: {path}")

    try:
        dialect = csv.Sniffer().sniff(text[:8192], delimiters=",\t;|")
    except csv.Error:
        dialect = csv.excel

    reader = csv.DictReader(io.StringIO(text), dialect=dialect)
    if not reader.fieldnames:
        raise ValueError("CSV header not found. v0.0 requires a header row.")

    original_columns = list(reader.fieldnames)
    columns = [str(c).strip() for c in original_columns]
    rows: list[dict[str, str]] = []

    for raw in reader:
        row: dict[str, str] = {}
        for original, normalized in zip(original_columns, columns):
            value = raw.get(original, "")
            row[normalized] = "" if value is None else str(value)
        rows.append(row)

    return columns, rows, encoding, getattr(dialect, "delimiter", ",")


def normalize_column_name(name: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", name.strip().lower()).strip("_")


def is_key_like_column(column: str) -> bool:
    normalized = normalize_column_name(column)
    return any(hint in normalized for hint in KEY_HINTS)


def is_empty_like(value: str) -> bool:
    return value.strip().lower() in EMPTY_MARKERS


def is_excel_error(value: str) -> bool:
    return value.strip().upper() in EXCEL_ERROR_VALUES


def to_number(value: str) -> float | None:
    raw = value.strip()
    if raw == "":
        return None

    cleaned = raw.replace(",", "").replace("$", "").replace("NT$", "").strip()
    cleaned = cleaned.replace("％", "%")
    if cleaned.endswith("%"):
        cleaned = cleaned[:-1].strip()

    if not re.fullmatch(r"[-+]?\d+(\.\d+)?([eE][-+]?\d+)?", cleaned):
        return None

    try:
        return float(cleaned)
    except ValueError:
        return None


def classify_cell(value: str) -> str:
    if is_empty_like(value):
        return "empty"
    if is_excel_error(value):
        return "error"
    if to_number(value) is not None:
        return "numeric"
    return "text"


def visible(value: str, limit: int = 90) -> str:
    rendered = value.replace("\t", "\\t").replace("\r", "\\r").replace("\n", "\\n")
    rendered = rendered.replace("\u00a0", "\\u00A0")
    if len(rendered) > limit:
        return rendered[: limit - 3] + "..."
    return rendered


def excel_row_number(zero_based_index: int) -> int:
    return zero_based_index + 2


def state_id(row_number: int | None, column: str | None) -> str:
    if row_number is None and column is None:
        return "TABLE"
    if row_number is None:
        return f"C::{column}"
    if column is None:
        return f"R{row_number}"
    return f"R{row_number}C::{column}"


def make_finding(
    findings: list[dict],
    severity: str,
    rule_id: str,
    row_number: int | None,
    column: str | None,
    value: str,
    why: str,
    possible_cause: str,
) -> None:
    findings.append(
        {
            "severity": severity,
            "score": SEVERITY_SCORE[severity],
            "rule_id": rule_id,
            "location": state_id(row_number, column),
            "row_number": row_number,
            "column": column,
            "value": visible(value),
            "raw_value": value,
            "why": why,
            "possible_cause": possible_cause,
            "evidence_tier": "suspect_localization_only",
        }
    )


def normalized_key_value(value: str) -> str:
    cleaned = value.replace("\u00a0", " ")
    cleaned = cleaned.strip().lower()
    cleaned = re.sub(r"\s+", " ", cleaned)

    if re.fullmatch(r"0+\d+", cleaned):
        cleaned = cleaned.lstrip("0") or "0"

    if re.fullmatch(r"\d+\.0", cleaned):
        cleaned = cleaned[:-2]

    return cleaned


def profile_columns(columns: list[str], rows: list[dict[str, str]]) -> dict[str, dict]:
    profiles: dict[str, dict] = {}

    for column in columns:
        classes = Counter(classify_cell(row.get(column, "")) for row in rows)
        non_empty = len(rows) - classes["empty"]
        unique_values = {
            row.get(column, "").strip()
            for row in rows
            if not is_empty_like(row.get(column, ""))
        }

        profiles[column] = {
            "non_empty": non_empty,
            "empty": classes["empty"],
            "error": classes["error"],
            "numeric": classes["numeric"],
            "text": classes["text"],
            "numeric_ratio": classes["numeric"] / non_empty if non_empty else 0.0,
            "unique": len(unique_values),
        }

    return profiles


def detect_missing_and_error_values(columns: list[str], rows: list[dict[str, str]], findings: list[dict]) -> None:
    for row_index, row in enumerate(rows):
        row_number = excel_row_number(row_index)
        for column in columns:
            value = row.get(column, "")

            if is_empty_like(value):
                make_finding(
                    findings,
                    "medium" if is_key_like_column(column) else "low",
                    "MISSING_VALUE",
                    row_number,
                    column,
                    value,
                    "Cell is empty or uses a missing-value marker.",
                    "Missing input, incomplete paste, export truncation, or intentionally blank value.",
                )

            if is_excel_error(value):
                make_finding(
                    findings,
                    "high",
                    "EXCEL_ERROR_VALUE",
                    row_number,
                    column,
                    value,
                    "Cell contains an Excel-style error value.",
                    "Broken formula, lookup failure, range mismatch, invalid operation, or upstream dirty value.",
                )


def detect_dirty_text(columns: list[str], rows: list[dict[str, str]], findings: list[dict]) -> None:
    control_char_pattern = re.compile(r"[\x00-\x08\x0B\x0C\x0E-\x1F]")

    for row_index, row in enumerate(rows):
        row_number = excel_row_number(row_index)
        for column in columns:
            value = row.get(column, "")
            if value == "":
                continue

            has_outer_space = value != value.strip()
            has_nbsp = "\u00a0" in value
            has_control = bool(control_char_pattern.search(value))

            if has_outer_space or has_nbsp or has_control:
                reasons = []
                if has_outer_space:
                    reasons.append("leading/trailing whitespace")
                if has_nbsp:
                    reasons.append("non-breaking space")
                if has_control:
                    reasons.append("control character")

                make_finding(
                    findings,
                    "medium",
                    "DIRTY_TEXT_VALUE",
                    row_number,
                    column,
                    value,
                    f"Text contains dirty formatting: {', '.join(reasons)}.",
                    "Copy-paste contamination, hidden whitespace, exported system padding, or manual edit drift.",
                )


def detect_leading_zero_key_risk(columns: list[str], rows: list[dict[str, str]], findings: list[dict]) -> None:
    for column in columns:
        if not is_key_like_column(column):
            continue

        for row_index, row in enumerate(rows):
            row_number = excel_row_number(row_index)
            value = row.get(column, "").strip()

            if re.fullmatch(r"0+\d+", value):
                make_finding(
                    findings,
                    "medium",
                    "LEADING_ZERO_KEY_RISK",
                    row_number,
                    column,
                    value,
                    "Key-like value has leading zeros. Excel or CSV import may silently convert it.",
                    "ID stored as text in one table and number in another; possible lookup failure.",
                )


def detect_type_mixing(columns: list[str], rows: list[dict[str, str]], profiles: dict[str, dict], findings: list[dict]) -> None:
    for column in columns:
        profile = profiles[column]
        if profile["non_empty"] < 4:
            continue

        ratio = profile["numeric_ratio"]
        if not (0.10 <= ratio <= 0.90):
            continue

        majority = "numeric" if ratio >= 0.50 else "text"
        minority = "text" if majority == "numeric" else "numeric"

        for row_index, row in enumerate(rows):
            value = row.get(column, "")
            cell_type = classify_cell(value)
            if cell_type == minority:
                make_finding(
                    findings,
                    "medium",
                    "COLUMN_TYPE_MIXING",
                    excel_row_number(row_index),
                    column,
                    value,
                    f"Column mixes numeric and text-like values. This cell is {cell_type}, while the column is mostly {majority}.",
                    "Text-vs-number mismatch, pasted value, import conversion, or inconsistent data entry.",
                )


def detect_duplicate_key_candidates(columns: list[str], rows: list[dict[str, str]], profiles: dict[str, dict], findings: list[dict]) -> None:
    for column in columns:
        profile = profiles[column]
        if profile["non_empty"] == 0:
            continue

        unique_ratio = profile["unique"] / profile["non_empty"] if profile["non_empty"] else 0
        candidate = is_key_like_column(column) or unique_ratio >= 0.80

        if not candidate:
            continue

        groups: dict[str, list[tuple[int, str]]] = defaultdict(list)

        for row_index, row in enumerate(rows):
            value = row.get(column, "")
            if is_empty_like(value) or is_excel_error(value):
                continue

            norm = normalized_key_value(value)
            if norm:
                groups[norm].append((excel_row_number(row_index), value))

        for norm, members in groups.items():
            if len(members) <= 1:
                continue

            rows_text = ", ".join(str(row_number) for row_number, _ in members)
            sample_values = ", ".join(visible(value) for _, value in members[:5])
            distinct_raw = {value for _, value in members}

            if len(distinct_raw) > 1:
                make_finding(
                    findings,
                    "high",
                    "NORMALIZED_DUPLICATE_KEY",
                    None,
                    column,
                    sample_values,
                    f"Multiple key-like values normalize to the same identity `{norm}` at rows {rows_text}.",
                    "Whitespace, casing, leading zero, or type normalization may collapse distinct-looking keys.",
                )
            else:
                make_finding(
                    findings,
                    "medium",
                    "DUPLICATE_KEY_CANDIDATE",
                    None,
                    column,
                    sample_values,
                    f"Duplicate key-like value appears at rows {rows_text}.",
                    "Duplicate record, many-to-one lookup, repeated export row, or non-unique identifier.",
                )


def numeric_values_for_column(rows: list[dict[str, str]], column: str) -> list[tuple[int, float, str]]:
    values = []
    for row_index, row in enumerate(rows):
        raw = row.get(column, "")
        number = to_number(raw)
        if number is not None and math.isfinite(number):
            values.append((excel_row_number(row_index), number, raw))
    return values


def detect_numeric_outliers(columns: list[str], rows: list[dict[str, str]], profiles: dict[str, dict], findings: list[dict]) -> None:
    for column in columns:
        profile = profiles[column]

        if is_key_like_column(column):
            continue
        if profile["numeric"] < 5 or profile["numeric_ratio"] < 0.70:
            continue

        values = numeric_values_for_column(rows, column)
        numbers = [number for _, number, _ in values]
        if len(numbers) < 5:
            continue

        median = statistics.median(numbers)
        deviations = [abs(number - median) for number in numbers]
        mad = statistics.median(deviations)

        if mad == 0:
            non_zero = [dev for dev in deviations if dev > 0]
            mad = statistics.median(non_zero) if non_zero else 0

        for row_number, number, raw in values:
            reasons = []

            if mad > 0 and abs(number - median) > 8 * mad:
                reasons.append(f"value is far from column median {median:g} using MAD threshold")

            if median != 0:
                ratio = abs(number / median)
                if ratio >= 10 or ratio <= 0.10:
                    reasons.append(f"value/median ratio is approximately {ratio:g}")

            if reasons:
                make_finding(
                    findings,
                    "high",
                    "NUMERIC_OUTLIER",
                    row_number,
                    column,
                    raw,
                    "; ".join(reasons),
                    "Extra zero, unit mismatch, wrong paste, wrong row alignment, or true rare event requiring review.",
                )


def detect_magnitude_anomalies(columns: list[str], rows: list[dict[str, str]], profiles: dict[str, dict], findings: list[dict]) -> None:
    for column in columns:
        profile = profiles[column]

        if is_key_like_column(column):
            continue
        if profile["numeric"] < 5 or profile["numeric_ratio"] < 0.70:
            continue

        values = numeric_values_for_column(rows, column)
        numbers = [abs(number) for _, number, _ in values if number != 0]
        if len(numbers) < 5:
            continue

        median = statistics.median(numbers)
        if median == 0:
            continue

        for row_number, number, raw in values:
            if number == 0:
                continue

            ratio = abs(number) / median
            near_power_of_ten = (
                8 <= ratio <= 12.5
                or 80 <= ratio <= 125
                or 800 <= ratio <= 1250
                or 0.08 <= ratio <= 0.125
                or 0.008 <= ratio <= 0.0125
            )

            if near_power_of_ten:
                make_finding(
                    findings,
                    "high",
                    "MAGNITUDE_ANOMALY",
                    row_number,
                    column,
                    raw,
                    f"Value is near a power-of-ten jump relative to median {median:g}; ratio approximately {ratio:g}.",
                    "Possible extra zero, missing zero, unit mismatch, decimal shift, or scale conversion error.",
                )


def detect_domain_name_rules(columns: list[str], rows: list[dict[str, str]], findings: list[dict]) -> None:
    for column in columns:
        normalized = normalize_column_name(column)

        for row_index, row in enumerate(rows):
            raw = row.get(column, "")
            number = to_number(raw)
            if number is None:
                continue

            row_number = excel_row_number(row_index)

            if "density" in normalized and number < 0:
                make_finding(
                    findings,
                    "high",
                    "DOMAIN_NEGATIVE_DENSITY",
                    row_number,
                    column,
                    raw,
                    "Density-like column contains a negative value.",
                    "Sign error, pasted wrong field, unit mismatch, or invalid experimental record.",
                )

            if ("temperature" in normalized or normalized in {"temp", "temperature_c"}) and (number < -273.15 or number > 5000):
                make_finding(
                    findings,
                    "high",
                    "DOMAIN_TEMPERATURE_RANGE",
                    row_number,
                    column,
                    raw,
                    "Temperature-like value is outside a broad physical plausibility range.",
                    "Unit mismatch, extra digits, copied wrong column, or sensor/export error.",
                )

            if ("pct" in normalized or "percent" in normalized or normalized.endswith("_percentage")) and (number < 0 or number > 100.0001):
                make_finding(
                    findings,
                    "medium",
                    "DOMAIN_PERCENT_RANGE",
                    row_number,
                    column,
                    raw,
                    "Percentage-like column is outside 0-100 range.",
                    "Composition total mismatch, unit mismatch, or percentage/fraction confusion.",
                )

            if ("hour" in normalized or "hours" in normalized) and (number < 0 or number > 24):
                make_finding(
                    findings,
                    "medium",
                    "DOMAIN_HOURS_RANGE",
                    row_number,
                    column,
                    raw,
                    "Hours-like value is outside a typical 0-24 daily range.",
                    "Duplicate entry, weekly hours mixed with daily hours, wrong unit, or payroll export issue.",
                )


def find_first_column(columns: list[str], candidates: tuple[str, ...]) -> str | None:
    normalized_map = {column: normalize_column_name(column) for column in columns}

    for candidate in candidates:
        for column, normalized in normalized_map.items():
            if normalized == candidate:
                return column

    for candidate in candidates:
        for column, normalized in normalized_map.items():
            if candidate in normalized:
                return column

    return None


def detect_simple_arithmetic_relations(columns: list[str], rows: list[dict[str, str]], findings: list[dict]) -> None:
    quantity_col = find_first_column(columns, ("quantity", "qty", "units", "count"))
    price_col = find_first_column(columns, ("unit_price", "price", "unit_cost", "rate", "cost"))
    total_col = find_first_column(columns, ("total", "line_total", "amount", "extended_price"))

    if not (quantity_col and price_col and total_col):
        return

    for row_index, row in enumerate(rows):
        q_raw = row.get(quantity_col, "")
        p_raw = row.get(price_col, "")
        t_raw = row.get(total_col, "")

        q = to_number(q_raw)
        p = to_number(p_raw)
        observed = to_number(t_raw)

        if q is None or p is None or observed is None:
            continue

        expected = q * p
        tolerance = max(0.01, abs(expected) * 0.02)

        if abs(expected - observed) > tolerance:
            make_finding(
                findings,
                "high",
                "ARITHMETIC_RELATION_MISMATCH",
                excel_row_number(row_index),
                total_col,
                t_raw,
                f"Expected {quantity_col} * {price_col} approximately {expected:g}, but observed {total_col} = {observed:g}.",
                "Wrong total formula, pasted wrong total, unit price typo, quantity typo, or row alignment mismatch.",
            )


def analyze(path: Path) -> dict:
    columns, rows, encoding, delimiter = load_csv(path)
    profiles = profile_columns(columns, rows)
    findings: list[dict] = []

    detect_missing_and_error_values(columns, rows, findings)
    detect_dirty_text(columns, rows, findings)
    detect_leading_zero_key_risk(columns, rows, findings)
    detect_domain_name_rules(columns, rows, findings)
    detect_type_mixing(columns, rows, profiles, findings)
    detect_duplicate_key_candidates(columns, rows, profiles, findings)
    detect_numeric_outliers(columns, rows, profiles, findings)
    detect_magnitude_anomalies(columns, rows, profiles, findings)
    detect_simple_arithmetic_relations(columns, rows, findings)

    findings.sort(key=lambda f: (-f["score"], f["rule_id"], f["location"]))

    return {
        "path": path,
        "columns": columns,
        "rows": rows,
        "encoding": encoding,
        "delimiter": delimiter,
        "profiles": profiles,
        "findings": findings,
    }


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


def summarize_rows(findings: list[dict], limit: int = 10) -> list[list[object]]:
    row_scores: dict[int, int] = defaultdict(int)
    row_rules: dict[int, set[str]] = defaultdict(set)
    row_columns: dict[int, set[str]] = defaultdict(set)

    for finding in findings:
        row_number = finding.get("row_number")
        if row_number is None:
            continue

        row_scores[row_number] += finding["score"]
        row_rules[row_number].add(finding["rule_id"])
        if finding.get("column"):
            row_columns[row_number].add(finding["column"])

    ranked = sorted(row_scores.items(), key=lambda item: (-item[1], item[0]))[:limit]

    return [
        [
            row_number,
            score,
            ", ".join(sorted(row_columns[row_number])),
            ", ".join(sorted(row_rules[row_number])),
        ]
        for row_number, score in ranked
    ]


def summarize_columns(findings: list[dict], limit: int = 20) -> list[list[object]]:
    column_scores: dict[str, int] = defaultdict(int)
    column_counts: dict[str, int] = defaultdict(int)
    column_rules: dict[str, set[str]] = defaultdict(set)

    for finding in findings:
        column = finding.get("column")
        if not column:
            continue

        column_scores[column] += finding["score"]
        column_counts[column] += 1
        column_rules[column].add(finding["rule_id"])

    ranked = sorted(column_scores.items(), key=lambda item: (-item[1], item[0]))[:limit]

    return [
        [
            column,
            score,
            column_counts[column],
            ", ".join(sorted(column_rules[column])),
        ]
        for column, score in ranked
    ]


def generate_report(result: dict, max_findings: int = 80) -> str:
    findings = result["findings"]
    profiles = result["profiles"]
    severity_counts = Counter(f["severity"] for f in findings)
    rule_counts = Counter(f["rule_id"] for f in findings)

    finding_rows = [
        [
            i,
            f["severity"],
            f["score"],
            f["location"],
            f["rule_id"],
            f["value"],
            f["why"],
            f["possible_cause"],
        ]
        for i, f in enumerate(findings[:max_findings], start=1)
    ]

    rule_rows = [
        [rule_id, count]
        for rule_id, count in sorted(rule_counts.items(), key=lambda item: (-item[1], item[0]))
    ]

    profile_rows = []
    for column in result["columns"]:
        p = profiles[column]
        profile_rows.append(
            [
                column,
                p["non_empty"],
                p["empty"],
                p["error"],
                p["numeric"],
                p["text"],
                f'{p["numeric_ratio"]:.2f}',
                p["unique"],
            ]
        )

    return f"""# SALT-MAP Lite Report

## Summary

- Version: `{VERSION}`
- Generated at: `{datetime.now().isoformat(timespec="seconds")}`
- Input file: `{result["path"]}`
- Encoding: `{result["encoding"]}`
- Delimiter: `{result["delimiter"]}`
- Rows scanned: `{len(result["rows"])}`
- Columns scanned: `{len(result["columns"])}`
- Findings: `{len(findings)}`
- High severity: `{severity_counts.get("high", 0)}`
- Medium severity: `{severity_counts.get("medium", 0)}`
- Low severity: `{severity_counts.get("low", 0)}`
- Evidence tier: `suspect_localization_only`

## Top Suspicious Rows

{render_table(["CSV row", "score", "columns", "rules"], summarize_rows(findings))}

## Suspicious Columns

{render_table(["column", "score", "finding_count", "rules"], summarize_columns(findings))}

## Rule Counts

{render_table(["rule_id", "count"], rule_rows)}

## Findings

{render_table(["#", "severity", "score", "location", "rule", "value", "why suspicious", "possible cause"], finding_rows)}

## Column Profiles

{render_table(["column", "non_empty", "empty", "errors", "numeric", "text", "numeric_ratio", "unique"], profile_rows)}

## Claim Boundary

This report identifies suspicious rows, cells, and columns only.

It does not identify the original user action because no before or after file and no action log was provided.

## Missing Evidence

- No before or after file.
- No action log.
- No spreadsheet formula dependency graph.
- No workbook-level calculation state.
- No human-confirmed business rule file.

## Interpretation

Use this report as a triage map, not as final proof.

Recommended workflow:

1. Review suspicious state.
2. Check source file.
3. Compare with before or after version if available.
4. Add action-log attribution in a later version.
"""


def parse_args(argv: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="SALT-MAP Lite v0.0: local-first CSV suspicious-state mapper.")
    parser.add_argument("input", help="Path to input CSV file.")
    parser.add_argument("--out", default="reports/report.md", help="Path to output Markdown report.")
    parser.add_argument("--max-findings", type=int, default=80, help="Maximum findings to include in report.")
    return parser.parse_args(argv)


def main(argv: list[str]) -> int:
    args = parse_args(argv)

    try:
        result = analyze(Path(args.input))
        report = generate_report(result, max_findings=args.max_findings)

        output_path = Path(args.out)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_text(report, encoding="utf-8")

        severity_counts = Counter(f["severity"] for f in result["findings"])

        print("SALT-MAP Lite v0.0 PASS")
        print(f"Input: {args.input}")
        print(f"Output: {output_path}")
        print(f"Rows: {len(result['rows'])}")
        print(f"Columns: {len(result['columns'])}")
        print(f"Findings: {len(result['findings'])}")
        print(f"High: {severity_counts.get('high', 0)}")
        print(f"Medium: {severity_counts.get('medium', 0)}")
        print(f"Low: {severity_counts.get('low', 0)}")
        return 0

    except Exception as exc:
        print("SALT-MAP Lite v0.0 FAIL-LOUD", file=sys.stderr)
        print(f"Error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
