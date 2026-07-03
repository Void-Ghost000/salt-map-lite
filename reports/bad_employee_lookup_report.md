# SALT-MAP Lite Report

## Summary

- Version: `0.0.0`
- Generated at: `2026-07-03T09:15:43`
- Input file: `sample_data\bad_employee_lookup.csv`
- Encoding: `utf-8-sig`
- Delimiter: `,`
- Rows scanned: `10`
- Columns scanned: `4`
- Findings: `12`
- High severity: `4`
- Medium severity: `7`
- Low severity: `1`
- Evidence tier: `suspect_localization_only`

## Top Suspicious Rows

| CSV row | score | columns | rules |
| --- | --- | --- | --- |
| 9 | 5 | hours | DOMAIN_HOURS_RANGE, NUMERIC_OUTLIER |
| 2 | 4 | employee_id | COLUMN_TYPE_MIXING, LEADING_ZERO_KEY_RISK |
| 4 | 4 | employee_id | COLUMN_TYPE_MIXING, DIRTY_TEXT_VALUE |
| 10 | 3 | hours | EXCEL_ERROR_VALUE |
| 3 | 2 | employee_id | COLUMN_TYPE_MIXING |
| 6 | 2 | employee_id | DIRTY_TEXT_VALUE |
| 8 | 1 | hours | MISSING_VALUE |


## Suspicious Columns

| column | score | finding_count | rules |
| --- | --- | --- | --- |
| employee_id | 18 | 8 | COLUMN_TYPE_MIXING, DIRTY_TEXT_VALUE, LEADING_ZERO_KEY_RISK, NORMALIZED_DUPLICATE_KEY |
| hours | 9 | 4 | DOMAIN_HOURS_RANGE, EXCEL_ERROR_VALUE, MISSING_VALUE, NUMERIC_OUTLIER |


## Rule Counts

| rule_id | count |
| --- | --- |
| COLUMN_TYPE_MIXING | 3 |
| DIRTY_TEXT_VALUE | 2 |
| NORMALIZED_DUPLICATE_KEY | 2 |
| DOMAIN_HOURS_RANGE | 1 |
| EXCEL_ERROR_VALUE | 1 |
| LEADING_ZERO_KEY_RISK | 1 |
| MISSING_VALUE | 1 |
| NUMERIC_OUTLIER | 1 |


## Findings

| # | severity | score | location | rule | value | why suspicious | possible cause |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | high | 3 | R10C::hours | EXCEL_ERROR_VALUE | #N/A | Cell contains an Excel-style error value. | Broken formula, lookup failure, range mismatch, invalid operation, or upstream dirty value. |
| 2 | high | 3 | C::employee_id | NORMALIZED_DUPLICATE_KEY | 00123, 123, 123  | Multiple key-like values normalize to the same identity `123` at rows 2, 3, 4. | Whitespace, casing, leading zero, or type normalization may collapse distinct-looking keys. |
| 3 | high | 3 | C::employee_id | NORMALIZED_DUPLICATE_KEY | EMP-001, EMP-001  | Multiple key-like values normalize to the same identity `emp-001` at rows 5, 6. | Whitespace, casing, leading zero, or type normalization may collapse distinct-looking keys. |
| 4 | high | 3 | R9C::hours | NUMERIC_OUTLIER | 28 | value is far from column median 8 using MAD threshold | Extra zero, unit mismatch, wrong paste, wrong row alignment, or true rare event requiring review. |
| 5 | medium | 2 | R2C::employee_id | COLUMN_TYPE_MIXING | 00123 | Column mixes numeric and text-like values. This cell is numeric, while the column is mostly text. | Text-vs-number mismatch, pasted value, import conversion, or inconsistent data entry. |
| 6 | medium | 2 | R3C::employee_id | COLUMN_TYPE_MIXING | 123 | Column mixes numeric and text-like values. This cell is numeric, while the column is mostly text. | Text-vs-number mismatch, pasted value, import conversion, or inconsistent data entry. |
| 7 | medium | 2 | R4C::employee_id | COLUMN_TYPE_MIXING | 123  | Column mixes numeric and text-like values. This cell is numeric, while the column is mostly text. | Text-vs-number mismatch, pasted value, import conversion, or inconsistent data entry. |
| 8 | medium | 2 | R4C::employee_id | DIRTY_TEXT_VALUE | 123  | Text contains dirty formatting: leading/trailing whitespace. | Copy-paste contamination, hidden whitespace, exported system padding, or manual edit drift. |
| 9 | medium | 2 | R6C::employee_id | DIRTY_TEXT_VALUE | EMP-001  | Text contains dirty formatting: leading/trailing whitespace. | Copy-paste contamination, hidden whitespace, exported system padding, or manual edit drift. |
| 10 | medium | 2 | R9C::hours | DOMAIN_HOURS_RANGE | 28 | Hours-like value is outside a typical 0-24 daily range. | Duplicate entry, weekly hours mixed with daily hours, wrong unit, or payroll export issue. |
| 11 | medium | 2 | R2C::employee_id | LEADING_ZERO_KEY_RISK | 00123 | Key-like value has leading zeros. Excel or CSV import may silently convert it. | ID stored as text in one table and number in another; possible lookup failure. |
| 12 | low | 1 | R8C::hours | MISSING_VALUE |  | Cell is empty or uses a missing-value marker. | Missing input, incomplete paste, export truncation, or intentionally blank value. |


## Column Profiles

| column | non_empty | empty | errors | numeric | text | numeric_ratio | unique |
| --- | --- | --- | --- | --- | --- | --- | --- |
| employee_id | 10 | 0 | 0 | 3 | 7 | 0.30 | 8 |
| hours | 9 | 1 | 1 | 8 | 0 | 0.89 | 5 |
| department | 10 | 0 | 0 | 0 | 10 | 0.00 | 3 |
| source_note | 10 | 0 | 0 | 0 | 10 | 0.00 | 7 |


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
