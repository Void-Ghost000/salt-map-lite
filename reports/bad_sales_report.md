# SALT-MAP Lite Report

## Summary

- Version: `0.0.0`
- Generated at: `2026-07-03T09:15:41`
- Input file: `sample_data\bad_sales.csv`
- Encoding: `utf-8-sig`
- Delimiter: `,`
- Rows scanned: `10`
- Columns scanned: `6`
- Findings: `13`
- High severity: `4`
- Medium severity: `8`
- Low severity: `1`
- Evidence tier: `suspect_localization_only`

## Top Suspicious Rows

| CSV row | score | columns | rules |
| --- | --- | --- | --- |
| 6 | 9 | total, unit_price | ARITHMETIC_RELATION_MISMATCH, MAGNITUDE_ANOMALY, NUMERIC_OUTLIER |
| 11 | 3 | total | EXCEL_ERROR_VALUE |
| 7 | 2 | customer_id | DIRTY_TEXT_VALUE |
| 8 | 2 | quantity | COLUMN_TYPE_MIXING |
| 10 | 1 | unit_price | MISSING_VALUE |


## Suspicious Columns

| column | score | finding_count | rules |
| --- | --- | --- | --- |
| sku | 10 | 5 | DUPLICATE_KEY_CANDIDATE |
| total | 8 | 3 | ARITHMETIC_RELATION_MISMATCH, DUPLICATE_KEY_CANDIDATE, EXCEL_ERROR_VALUE |
| unit_price | 7 | 3 | MAGNITUDE_ANOMALY, MISSING_VALUE, NUMERIC_OUTLIER |
| customer_id | 2 | 1 | DIRTY_TEXT_VALUE |
| quantity | 2 | 1 | COLUMN_TYPE_MIXING |


## Rule Counts

| rule_id | count |
| --- | --- |
| DUPLICATE_KEY_CANDIDATE | 6 |
| ARITHMETIC_RELATION_MISMATCH | 1 |
| COLUMN_TYPE_MIXING | 1 |
| DIRTY_TEXT_VALUE | 1 |
| EXCEL_ERROR_VALUE | 1 |
| MAGNITUDE_ANOMALY | 1 |
| MISSING_VALUE | 1 |
| NUMERIC_OUTLIER | 1 |


## Findings

| # | severity | score | location | rule | value | why suspicious | possible cause |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | high | 3 | R6C::total | ARITHMETIC_RELATION_MISMATCH | 9000 | Expected quantity * unit_price approximately 90000, but observed total = 9000. | Wrong total formula, pasted wrong total, unit price typo, quantity typo, or row alignment mismatch. |
| 2 | high | 3 | R11C::total | EXCEL_ERROR_VALUE | #VALUE! | Cell contains an Excel-style error value. | Broken formula, lookup failure, range mismatch, invalid operation, or upstream dirty value. |
| 3 | high | 3 | R6C::unit_price | MAGNITUDE_ANOMALY | 45000 | Value is near a power-of-ten jump relative to median 3900; ratio approximately 11.5385. | Possible extra zero, missing zero, unit mismatch, decimal shift, or scale conversion error. |
| 4 | high | 3 | R6C::unit_price | NUMERIC_OUTLIER | 45000 | value is far from column median 3900 using MAD threshold; value/median ratio is approximately 11.5385 | Extra zero, unit mismatch, wrong paste, wrong row alignment, or true rare event requiring review. |
| 5 | medium | 2 | R8C::quantity | COLUMN_TYPE_MIXING | two | Column mixes numeric and text-like values. This cell is text, while the column is mostly numeric. | Text-vs-number mismatch, pasted value, import conversion, or inconsistent data entry. |
| 6 | medium | 2 | R7C::customer_id | DIRTY_TEXT_VALUE | C006  | Text contains dirty formatting: leading/trailing whitespace. | Copy-paste contamination, hidden whitespace, exported system padding, or manual edit drift. |
| 7 | medium | 2 | C::sku | DUPLICATE_KEY_CANDIDATE | SKU-ALPHA, SKU-ALPHA | Duplicate key-like value appears at rows 2, 7. | Duplicate record, many-to-one lookup, repeated export row, or non-unique identifier. |
| 8 | medium | 2 | C::sku | DUPLICATE_KEY_CANDIDATE | SKU-BETA, SKU-BETA | Duplicate key-like value appears at rows 3, 8. | Duplicate record, many-to-one lookup, repeated export row, or non-unique identifier. |
| 9 | medium | 2 | C::sku | DUPLICATE_KEY_CANDIDATE | SKU-GAMMA, SKU-GAMMA | Duplicate key-like value appears at rows 4, 9. | Duplicate record, many-to-one lookup, repeated export row, or non-unique identifier. |
| 10 | medium | 2 | C::sku | DUPLICATE_KEY_CANDIDATE | SKU-DELTA, SKU-DELTA | Duplicate key-like value appears at rows 5, 10. | Duplicate record, many-to-one lookup, repeated export row, or non-unique identifier. |
| 11 | medium | 2 | C::sku | DUPLICATE_KEY_CANDIDATE | SKU-OMEGA, SKU-OMEGA | Duplicate key-like value appears at rows 6, 11. | Duplicate record, many-to-one lookup, repeated export row, or non-unique identifier. |
| 12 | medium | 2 | C::total | DUPLICATE_KEY_CANDIDATE | 7800, 7800 | Duplicate key-like value appears at rows 5, 10. | Duplicate record, many-to-one lookup, repeated export row, or non-unique identifier. |
| 13 | low | 1 | R10C::unit_price | MISSING_VALUE |  | Cell is empty or uses a missing-value marker. | Missing input, incomplete paste, export truncation, or intentionally blank value. |


## Column Profiles

| column | non_empty | empty | errors | numeric | text | numeric_ratio | unique |
| --- | --- | --- | --- | --- | --- | --- | --- |
| order_id | 10 | 0 | 0 | 0 | 10 | 0.00 | 10 |
| sku | 10 | 0 | 0 | 0 | 10 | 0.00 | 5 |
| quantity | 10 | 0 | 0 | 9 | 1 | 0.90 | 5 |
| unit_price | 9 | 1 | 0 | 9 | 0 | 1.00 | 7 |
| total | 10 | 0 | 1 | 9 | 0 | 0.90 | 9 |
| customer_id | 10 | 0 | 0 | 0 | 10 | 0.00 | 10 |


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
