# SALT-MAP Lite v0.1a Root-Cause Tree Report

## Summary

- Version: `0.1.1`
- Schema: `salt-map-lite-tree-v0.1a`
- Generated at: `2026-07-03T09:15:42`
- Input file: `sample_data\bad_sales.csv`
- Encoding: `utf-8-sig`
- Delimiter: `,`
- Rows scanned: `10`
- Columns scanned: `6`
- Root-cause groups: `8`
- Leaf findings: `13`
- High groups: `3`
- Medium groups: `4`
- Low groups: `1`
- Evidence tier: `suspect_localization_only`

## Root-Cause Group Summary

| group_id | severity | group_type | title | child_count | columns | rows | machine_action_hint |
| --- | --- | --- | --- | --- | --- | --- | --- |
| G001 | high | numeric_integrity | Numeric integrity risk in `unit_price` | 2 | unit_price | 6 | review_numeric_outliers_units_and_domain_constraints |
| G002 | high | arithmetic_invariant | Arithmetic invariant mismatch around `total` | 1 | total | 6 | verify_formula_or_row_alignment_before_reporting |
| G003 | high | missing_or_error_state | Missing or error-state risk in `total` | 1 | total | 11 | resolve_missing_values_and_spreadsheet_errors_before_ingestion |
| G004 | medium | identity_consistency | Identity consistency risk in `sku` | 5 | sku | 2, 3, 4, 5, 6, 7, 8, 9, 10, 11 | normalize_key_column_before_lookup_join_or_ai_ingestion |
| G005 | medium | column_type_drift | Column type drift in `quantity` | 1 | quantity | 8 | standardize_column_type_before_downstream_processing |
| G006 | medium | general_data_quality | General data quality risk in `total` | 1 | total | 5, 10 | review_group_before_downstream_use |
| G007 | medium | identity_consistency | Identity consistency risk in `customer_id` | 1 | customer_id | 7 | normalize_key_column_before_lookup_join_or_ai_ingestion |
| G008 | low | missing_or_error_state | Missing or error-state risk in `unit_price` | 1 | unit_price | 10 | resolve_missing_values_and_spreadsheet_errors_before_ingestion |


## Root-Cause Tree


<details open>
<summary>HIGH | Numeric integrity risk in `unit_price` | 2 findings</summary>

### Human summary

`unit_price` contains numeric values that may distort aggregation, reports, model features, or downstream metrics.

### Machine action hint

`review_numeric_outliers_units_and_domain_constraints`

### Affected scope

- Affected columns: `unit_price`
- Affected rows: `6`
- Downstream risks: `aggregation_distortion, business_or_scientific_metric_drift, model_feature_pollution`

### Child findings

| id | impact | state_id | rule | raw_value | normalized_value | related_rows | downstream_risk |
| --- | --- | --- | --- | --- | --- | --- | --- |
| F0003 | high | R6C::unit_price | MAGNITUDE_ANOMALY | 45000 |  | 6 | aggregation_distortion, model_feature_pollution, business_or_scientific_metric_drift |
| F0004 | high | R6C::unit_price | NUMERIC_OUTLIER | 45000 |  | 6 | aggregation_distortion, model_feature_pollution, business_or_scientific_metric_drift |


</details>


<details open>
<summary>HIGH | Arithmetic invariant mismatch around `total` | 1 findings</summary>

### Human summary

A simple arithmetic relationship appears inconsistent. Review row alignment, formulas, and pasted values.

### Machine action hint

`verify_formula_or_row_alignment_before_reporting`

### Affected scope

- Affected columns: `total`
- Affected rows: `6`
- Downstream risks: `billing_or_financial_miscalculation, downstream_metric_drift, reporting_total_mismatch`

### Child findings

| id | impact | state_id | rule | raw_value | normalized_value | related_rows | downstream_risk |
| --- | --- | --- | --- | --- | --- | --- | --- |
| F0001 | high | R6C::total | ARITHMETIC_RELATION_MISMATCH | 9000 |  | 6 | reporting_total_mismatch, billing_or_financial_miscalculation, downstream_metric_drift |


</details>


<details open>
<summary>HIGH | Missing or error-state risk in `total` | 1 findings</summary>

### Human summary

`total` contains missing values or explicit spreadsheet error states that may break downstream processing.

### Machine action hint

`resolve_missing_values_and_spreadsheet_errors_before_ingestion`

### Affected scope

- Affected columns: `total`
- Affected rows: `11`
- Downstream risks: `incomplete_record, pipeline_failure, silent_row_drop_or_formula_failure`

### Child findings

| id | impact | state_id | rule | raw_value | normalized_value | related_rows | downstream_risk |
| --- | --- | --- | --- | --- | --- | --- | --- |
| F0002 | high | R11C::total | EXCEL_ERROR_VALUE | #VALUE! |  | 11 | incomplete_record, pipeline_failure, silent_row_drop_or_formula_failure |


</details>


<details open>
<summary>MEDIUM | Identity consistency risk in `sku` | 5 findings</summary>

### Human summary

`sku` appears to be an identity/key column. Inconsistent formatting can break exact lookup, join, deduplication, reporting, or AI ingestion.

### Machine action hint

`normalize_key_column_before_lookup_join_or_ai_ingestion`

### Affected scope

- Affected columns: `sku`
- Affected rows: `2, 3, 4, 5, 6, 7, 8, 9, 10, 11`
- Downstream risks: `ai_pipeline_identity_split_or_merge, dedup_error, join_key_collision, lookup_mismatch`

### Child findings

| id | impact | state_id | rule | raw_value | normalized_value | related_rows | downstream_risk |
| --- | --- | --- | --- | --- | --- | --- | --- |
| F0007 | medium | C::sku | DUPLICATE_KEY_CANDIDATE | SKU-ALPHA, SKU-ALPHA | sku-alpha, sku-alpha | 2, 7 | lookup_mismatch, join_key_collision, dedup_error, ai_pipeline_identity_split_or_merge |
| F0008 | medium | C::sku | DUPLICATE_KEY_CANDIDATE | SKU-BETA, SKU-BETA | sku-beta, sku-beta | 3, 8 | lookup_mismatch, join_key_collision, dedup_error, ai_pipeline_identity_split_or_merge |
| F0009 | medium | C::sku | DUPLICATE_KEY_CANDIDATE | SKU-GAMMA, SKU-GAMMA | sku-gamma, sku-gamma | 4, 9 | lookup_mismatch, join_key_collision, dedup_error, ai_pipeline_identity_split_or_merge |
| F0010 | medium | C::sku | DUPLICATE_KEY_CANDIDATE | SKU-DELTA, SKU-DELTA | sku-delta, sku-delta | 5, 10 | lookup_mismatch, join_key_collision, dedup_error, ai_pipeline_identity_split_or_merge |
| F0011 | medium | C::sku | DUPLICATE_KEY_CANDIDATE | SKU-OMEGA, SKU-OMEGA | sku-omega, sku-omega | 6, 11 | lookup_mismatch, join_key_collision, dedup_error, ai_pipeline_identity_split_or_merge |


</details>


<details open>
<summary>MEDIUM | Column type drift in `quantity` | 1 findings</summary>

### Human summary

`quantity` mixes data types. This can cause schema drift, sort/filter mismatch, or downstream parsing errors.

### Machine action hint

`standardize_column_type_before_downstream_processing`

### Affected scope

- Affected columns: `quantity`
- Affected rows: `8`
- Downstream risks: `ai_ingestion_schema_drift, filter_or_groupby_mismatch, type_casting_error`

### Child findings

| id | impact | state_id | rule | raw_value | normalized_value | related_rows | downstream_risk |
| --- | --- | --- | --- | --- | --- | --- | --- |
| F0005 | medium | R8C::quantity | COLUMN_TYPE_MIXING | two |  | 8 | type_casting_error, filter_or_groupby_mismatch, ai_ingestion_schema_drift |


</details>


<details open>
<summary>MEDIUM | General data quality risk in `total` | 1 findings</summary>

### Human summary

This group contains general suspicious table-state findings.

### Machine action hint

`review_group_before_downstream_use`

### Affected scope

- Affected columns: `total`
- Affected rows: `5, 10`
- Downstream risks: `general_data_quality_risk`

### Child findings

| id | impact | state_id | rule | raw_value | normalized_value | related_rows | downstream_risk |
| --- | --- | --- | --- | --- | --- | --- | --- |
| F0012 | medium | C::total | DUPLICATE_KEY_CANDIDATE | 7800, 7800 |  | 5, 10 | general_data_quality_risk |


</details>


<details open>
<summary>MEDIUM | Identity consistency risk in `customer_id` | 1 findings</summary>

### Human summary

`customer_id` appears to be an identity/key column. Inconsistent formatting can break exact lookup, join, deduplication, reporting, or AI ingestion.

### Machine action hint

`normalize_key_column_before_lookup_join_or_ai_ingestion`

### Affected scope

- Affected columns: `customer_id`
- Affected rows: `7`
- Downstream risks: `ai_pipeline_identity_split_or_merge, dedup_error, join_key_collision, lookup_mismatch`

### Child findings

| id | impact | state_id | rule | raw_value | normalized_value | related_rows | downstream_risk |
| --- | --- | --- | --- | --- | --- | --- | --- |
| F0006 | medium | R7C::customer_id | DIRTY_TEXT_VALUE | C006  | c006 | 7 | lookup_mismatch, join_key_collision, dedup_error, ai_pipeline_identity_split_or_merge |


</details>


<details open>
<summary>LOW | Missing or error-state risk in `unit_price` | 1 findings</summary>

### Human summary

`unit_price` contains missing values or explicit spreadsheet error states that may break downstream processing.

### Machine action hint

`resolve_missing_values_and_spreadsheet_errors_before_ingestion`

### Affected scope

- Affected columns: `unit_price`
- Affected rows: `10`
- Downstream risks: `incomplete_record, pipeline_failure, silent_row_drop_or_formula_failure`

### Child findings

| id | impact | state_id | rule | raw_value | normalized_value | related_rows | downstream_risk |
| --- | --- | --- | --- | --- | --- | --- | --- |
| F0013 | low | R10C::unit_price | MISSING_VALUE |  |  | 10 | incomplete_record, pipeline_failure, silent_row_drop_or_formula_failure |


</details>


## Flat Findings Appendix

| group_id | id | severity | state_id | rule | raw_value | normalized_value | related_rows | why |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| G002 | F0001 | high | R6C::total | ARITHMETIC_RELATION_MISMATCH | 9000 |  | 6 | Expected quantity * unit_price approximately 90000, but observed total = 9000. |
| G003 | F0002 | high | R11C::total | EXCEL_ERROR_VALUE | #VALUE! |  | 11 | Cell contains an Excel-style error value. |
| G001 | F0003 | high | R6C::unit_price | MAGNITUDE_ANOMALY | 45000 |  | 6 | Value is near a power-of-ten jump relative to median 3900; ratio approximately 11.5385. |
| G001 | F0004 | high | R6C::unit_price | NUMERIC_OUTLIER | 45000 |  | 6 | value is far from column median 3900 using MAD threshold; value/median ratio is approximately 11.5385 |
| G005 | F0005 | medium | R8C::quantity | COLUMN_TYPE_MIXING | two |  | 8 | Column mixes numeric and text-like values. This cell is text, while the column is mostly numeric. |
| G007 | F0006 | medium | R7C::customer_id | DIRTY_TEXT_VALUE | C006  | c006 | 7 | Text contains dirty formatting: leading/trailing whitespace. |
| G004 | F0007 | medium | C::sku | DUPLICATE_KEY_CANDIDATE | SKU-ALPHA, SKU-ALPHA | sku-alpha, sku-alpha | 2, 7 | Duplicate key-like value appears at rows 2, 7. |
| G004 | F0008 | medium | C::sku | DUPLICATE_KEY_CANDIDATE | SKU-BETA, SKU-BETA | sku-beta, sku-beta | 3, 8 | Duplicate key-like value appears at rows 3, 8. |
| G004 | F0009 | medium | C::sku | DUPLICATE_KEY_CANDIDATE | SKU-GAMMA, SKU-GAMMA | sku-gamma, sku-gamma | 4, 9 | Duplicate key-like value appears at rows 4, 9. |
| G004 | F0010 | medium | C::sku | DUPLICATE_KEY_CANDIDATE | SKU-DELTA, SKU-DELTA | sku-delta, sku-delta | 5, 10 | Duplicate key-like value appears at rows 5, 10. |
| G004 | F0011 | medium | C::sku | DUPLICATE_KEY_CANDIDATE | SKU-OMEGA, SKU-OMEGA | sku-omega, sku-omega | 6, 11 | Duplicate key-like value appears at rows 6, 11. |
| G006 | F0012 | medium | C::total | DUPLICATE_KEY_CANDIDATE | 7800, 7800 |  | 5, 10 | Duplicate key-like value appears at rows 5, 10. |
| G008 | F0013 | low | R10C::unit_price | MISSING_VALUE |  |  | 10 | Cell is empty or uses a missing-value marker. |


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
