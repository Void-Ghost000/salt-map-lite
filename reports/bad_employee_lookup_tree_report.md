# SALT-MAP Lite v0.1a Root-Cause Tree Report

## Summary

- Version: `0.1.1`
- Schema: `salt-map-lite-tree-v0.1a`
- Generated at: `2026-07-03T09:15:43`
- Input file: `sample_data\bad_employee_lookup.csv`
- Encoding: `utf-8-sig`
- Delimiter: `,`
- Rows scanned: `10`
- Columns scanned: `4`
- Root-cause groups: `3`
- Leaf findings: `12`
- High groups: `3`
- Medium groups: `0`
- Low groups: `0`
- Evidence tier: `suspect_localization_only`

## Root-Cause Group Summary

| group_id | severity | group_type | title | child_count | columns | rows | machine_action_hint |
| --- | --- | --- | --- | --- | --- | --- | --- |
| G001 | high | identity_consistency | Identity consistency risk in `employee_id` | 8 | employee_id | 2, 3, 4, 5, 6 | normalize_key_column_before_lookup_join_or_ai_ingestion |
| G002 | high | missing_or_error_state | Missing or error-state risk in `hours` | 2 | hours | 8, 10 | resolve_missing_values_and_spreadsheet_errors_before_ingestion |
| G003 | high | numeric_integrity | Numeric integrity risk in `hours` | 2 | hours | 9 | review_numeric_outliers_units_and_domain_constraints |


## Root-Cause Tree


<details open>
<summary>HIGH | Identity consistency risk in `employee_id` | 8 findings</summary>

### Human summary

`employee_id` appears to be an identity/key column. Inconsistent formatting can break exact lookup, join, deduplication, reporting, or AI ingestion.

### Machine action hint

`normalize_key_column_before_lookup_join_or_ai_ingestion`

### Affected scope

- Affected columns: `employee_id`
- Affected rows: `2, 3, 4, 5, 6`
- Downstream risks: `ai_pipeline_identity_split_or_merge, dedup_error, join_key_collision, lookup_mismatch`

### Child findings

| id | impact | state_id | rule | raw_value | normalized_value | related_rows | downstream_risk |
| --- | --- | --- | --- | --- | --- | --- | --- |
| F0002 | high | C::employee_id | NORMALIZED_DUPLICATE_KEY | 00123, 123, 123  | 123 | 2, 3, 4 | lookup_mismatch, join_key_collision, dedup_error, ai_pipeline_identity_split_or_merge |
| F0003 | high | C::employee_id | NORMALIZED_DUPLICATE_KEY | EMP-001, EMP-001  | emp-001 | 5, 6 | lookup_mismatch, join_key_collision, dedup_error, ai_pipeline_identity_split_or_merge |
| F0005 | medium | R2C::employee_id | COLUMN_TYPE_MIXING | 00123 | 123 | 2 | lookup_mismatch, join_key_collision, dedup_error, ai_pipeline_identity_split_or_merge |
| F0006 | medium | R3C::employee_id | COLUMN_TYPE_MIXING | 123 | 123 | 3 | lookup_mismatch, join_key_collision, dedup_error, ai_pipeline_identity_split_or_merge |
| F0007 | medium | R4C::employee_id | COLUMN_TYPE_MIXING | 123  | 123 | 4 | lookup_mismatch, join_key_collision, dedup_error, ai_pipeline_identity_split_or_merge |
| F0008 | medium | R4C::employee_id | DIRTY_TEXT_VALUE | 123  | 123 | 4 | lookup_mismatch, join_key_collision, dedup_error, ai_pipeline_identity_split_or_merge |
| F0009 | medium | R6C::employee_id | DIRTY_TEXT_VALUE | EMP-001  | emp-001 | 6 | lookup_mismatch, join_key_collision, dedup_error, ai_pipeline_identity_split_or_merge |
| F0011 | medium | R2C::employee_id | LEADING_ZERO_KEY_RISK | 00123 | 123 | 2 | lookup_mismatch, join_key_collision, dedup_error, ai_pipeline_identity_split_or_merge |


</details>


<details open>
<summary>HIGH | Missing or error-state risk in `hours` | 2 findings</summary>

### Human summary

`hours` contains missing values or explicit spreadsheet error states that may break downstream processing.

### Machine action hint

`resolve_missing_values_and_spreadsheet_errors_before_ingestion`

### Affected scope

- Affected columns: `hours`
- Affected rows: `8, 10`
- Downstream risks: `incomplete_record, pipeline_failure, silent_row_drop_or_formula_failure`

### Child findings

| id | impact | state_id | rule | raw_value | normalized_value | related_rows | downstream_risk |
| --- | --- | --- | --- | --- | --- | --- | --- |
| F0001 | high | R10C::hours | EXCEL_ERROR_VALUE | #N/A |  | 10 | incomplete_record, pipeline_failure, silent_row_drop_or_formula_failure |
| F0012 | low | R8C::hours | MISSING_VALUE |  |  | 8 | incomplete_record, pipeline_failure, silent_row_drop_or_formula_failure |


</details>


<details open>
<summary>HIGH | Numeric integrity risk in `hours` | 2 findings</summary>

### Human summary

`hours` contains numeric values that may distort aggregation, reports, model features, or downstream metrics.

### Machine action hint

`review_numeric_outliers_units_and_domain_constraints`

### Affected scope

- Affected columns: `hours`
- Affected rows: `9`
- Downstream risks: `aggregation_distortion, business_or_scientific_metric_drift, model_feature_pollution`

### Child findings

| id | impact | state_id | rule | raw_value | normalized_value | related_rows | downstream_risk |
| --- | --- | --- | --- | --- | --- | --- | --- |
| F0004 | high | R9C::hours | NUMERIC_OUTLIER | 28 |  | 9 | aggregation_distortion, model_feature_pollution, business_or_scientific_metric_drift |
| F0010 | medium | R9C::hours | DOMAIN_HOURS_RANGE | 28 |  | 9 | aggregation_distortion, model_feature_pollution, business_or_scientific_metric_drift |


</details>


## Flat Findings Appendix

| group_id | id | severity | state_id | rule | raw_value | normalized_value | related_rows | why |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| G002 | F0001 | high | R10C::hours | EXCEL_ERROR_VALUE | #N/A |  | 10 | Cell contains an Excel-style error value. |
| G001 | F0002 | high | C::employee_id | NORMALIZED_DUPLICATE_KEY | 00123, 123, 123  | 123 | 2, 3, 4 | Multiple key-like values normalize to the same identity `123` at rows 2, 3, 4. |
| G001 | F0003 | high | C::employee_id | NORMALIZED_DUPLICATE_KEY | EMP-001, EMP-001  | emp-001 | 5, 6 | Multiple key-like values normalize to the same identity `emp-001` at rows 5, 6. |
| G003 | F0004 | high | R9C::hours | NUMERIC_OUTLIER | 28 |  | 9 | value is far from column median 8 using MAD threshold |
| G001 | F0005 | medium | R2C::employee_id | COLUMN_TYPE_MIXING | 00123 | 123 | 2 | Column mixes numeric and text-like values. This cell is numeric, while the column is mostly text. |
| G001 | F0006 | medium | R3C::employee_id | COLUMN_TYPE_MIXING | 123 | 123 | 3 | Column mixes numeric and text-like values. This cell is numeric, while the column is mostly text. |
| G001 | F0007 | medium | R4C::employee_id | COLUMN_TYPE_MIXING | 123  | 123 | 4 | Column mixes numeric and text-like values. This cell is numeric, while the column is mostly text. |
| G001 | F0008 | medium | R4C::employee_id | DIRTY_TEXT_VALUE | 123  | 123 | 4 | Text contains dirty formatting: leading/trailing whitespace. |
| G001 | F0009 | medium | R6C::employee_id | DIRTY_TEXT_VALUE | EMP-001  | emp-001 | 6 | Text contains dirty formatting: leading/trailing whitespace. |
| G003 | F0010 | medium | R9C::hours | DOMAIN_HOURS_RANGE | 28 |  | 9 | Hours-like value is outside a typical 0-24 daily range. |
| G001 | F0011 | medium | R2C::employee_id | LEADING_ZERO_KEY_RISK | 00123 | 123 | 2 | Key-like value has leading zeros. Excel or CSV import may silently convert it. |
| G002 | F0012 | low | R8C::hours | MISSING_VALUE |  |  | 8 | Cell is empty or uses a missing-value marker. |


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
