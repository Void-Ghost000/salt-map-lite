# SALT-MAP Lite v0.1a Root-Cause Tree Report

## Summary

- Version: `0.1.1`
- Schema: `salt-map-lite-tree-v0.1a`
- Generated at: `2026-07-03T09:15:44`
- Input file: `sample_data\bad_science_data.csv`
- Encoding: `utf-8-sig`
- Delimiter: `,`
- Rows scanned: `10`
- Columns scanned: `5`
- Root-cause groups: `6`
- Leaf findings: `9`
- High groups: `4`
- Medium groups: `1`
- Low groups: `1`
- Evidence tier: `suspect_localization_only`

## Root-Cause Group Summary

| group_id | severity | group_type | title | child_count | columns | rows | machine_action_hint |
| --- | --- | --- | --- | --- | --- | --- | --- |
| G001 | high | numeric_integrity | Numeric integrity risk in `density_g_cm3` | 2 | density_g_cm3 | 5 | review_numeric_outliers_units_and_domain_constraints |
| G002 | high | numeric_integrity | Numeric integrity risk in `temperature_C` | 2 | temperature_C | 7 | review_numeric_outliers_units_and_domain_constraints |
| G003 | high | numeric_integrity | Numeric integrity risk in `tensile_strength_MPa` | 2 | tensile_strength_MPa | 6 | review_numeric_outliers_units_and_domain_constraints |
| G004 | high | missing_or_error_state | Missing or error-state risk in `tensile_strength_MPa` | 1 | tensile_strength_MPa | 8 | resolve_missing_values_and_spreadsheet_errors_before_ingestion |
| G005 | medium | numeric_integrity | Numeric integrity risk in `composition_total_pct` | 1 | composition_total_pct | 9 | review_numeric_outliers_units_and_domain_constraints |
| G006 | low | missing_or_error_state | Missing or error-state risk in `composition_total_pct` | 1 | composition_total_pct | 10 | resolve_missing_values_and_spreadsheet_errors_before_ingestion |


## Root-Cause Tree


<details open>
<summary>HIGH | Numeric integrity risk in `density_g_cm3` | 2 findings</summary>

### Human summary

`density_g_cm3` contains numeric values that may distort aggregation, reports, model features, or downstream metrics.

### Machine action hint

`review_numeric_outliers_units_and_domain_constraints`

### Affected scope

- Affected columns: `density_g_cm3`
- Affected rows: `5`
- Downstream risks: `aggregation_distortion, business_or_scientific_metric_drift, model_feature_pollution`

### Child findings

| id | impact | state_id | rule | raw_value | normalized_value | related_rows | downstream_risk |
| --- | --- | --- | --- | --- | --- | --- | --- |
| F0001 | high | R5C::density_g_cm3 | DOMAIN_NEGATIVE_DENSITY | -2.71 |  | 5 | aggregation_distortion, model_feature_pollution, business_or_scientific_metric_drift |
| F0005 | high | R5C::density_g_cm3 | NUMERIC_OUTLIER | -2.71 |  | 5 | aggregation_distortion, model_feature_pollution, business_or_scientific_metric_drift |


</details>


<details open>
<summary>HIGH | Numeric integrity risk in `temperature_C` | 2 findings</summary>

### Human summary

`temperature_C` contains numeric values that may distort aggregation, reports, model features, or downstream metrics.

### Machine action hint

`review_numeric_outliers_units_and_domain_constraints`

### Affected scope

- Affected columns: `temperature_C`
- Affected rows: `7`
- Downstream risks: `aggregation_distortion, business_or_scientific_metric_drift, model_feature_pollution`

### Child findings

| id | impact | state_id | rule | raw_value | normalized_value | related_rows | downstream_risk |
| --- | --- | --- | --- | --- | --- | --- | --- |
| F0002 | high | R7C::temperature_C | DOMAIN_TEMPERATURE_RANGE | 99999 |  | 7 | aggregation_distortion, model_feature_pollution, business_or_scientific_metric_drift |
| F0007 | high | R7C::temperature_C | NUMERIC_OUTLIER | 99999 |  | 7 | aggregation_distortion, model_feature_pollution, business_or_scientific_metric_drift |


</details>


<details open>
<summary>HIGH | Numeric integrity risk in `tensile_strength_MPa` | 2 findings</summary>

### Human summary

`tensile_strength_MPa` contains numeric values that may distort aggregation, reports, model features, or downstream metrics.

### Machine action hint

`review_numeric_outliers_units_and_domain_constraints`

### Affected scope

- Affected columns: `tensile_strength_MPa`
- Affected rows: `6`
- Downstream risks: `aggregation_distortion, business_or_scientific_metric_drift, model_feature_pollution`

### Child findings

| id | impact | state_id | rule | raw_value | normalized_value | related_rows | downstream_risk |
| --- | --- | --- | --- | --- | --- | --- | --- |
| F0004 | high | R6C::tensile_strength_MPa | MAGNITUDE_ANOMALY | 52600 |  | 6 | aggregation_distortion, model_feature_pollution, business_or_scientific_metric_drift |
| F0006 | high | R6C::tensile_strength_MPa | NUMERIC_OUTLIER | 52600 |  | 6 | aggregation_distortion, model_feature_pollution, business_or_scientific_metric_drift |


</details>


<details open>
<summary>HIGH | Missing or error-state risk in `tensile_strength_MPa` | 1 findings</summary>

### Human summary

`tensile_strength_MPa` contains missing values or explicit spreadsheet error states that may break downstream processing.

### Machine action hint

`resolve_missing_values_and_spreadsheet_errors_before_ingestion`

### Affected scope

- Affected columns: `tensile_strength_MPa`
- Affected rows: `8`
- Downstream risks: `incomplete_record, pipeline_failure, silent_row_drop_or_formula_failure`

### Child findings

| id | impact | state_id | rule | raw_value | normalized_value | related_rows | downstream_risk |
| --- | --- | --- | --- | --- | --- | --- | --- |
| F0003 | high | R8C::tensile_strength_MPa | EXCEL_ERROR_VALUE | #VALUE! |  | 8 | incomplete_record, pipeline_failure, silent_row_drop_or_formula_failure |


</details>


<details open>
<summary>MEDIUM | Numeric integrity risk in `composition_total_pct` | 1 findings</summary>

### Human summary

`composition_total_pct` contains numeric values that may distort aggregation, reports, model features, or downstream metrics.

### Machine action hint

`review_numeric_outliers_units_and_domain_constraints`

### Affected scope

- Affected columns: `composition_total_pct`
- Affected rows: `9`
- Downstream risks: `aggregation_distortion, business_or_scientific_metric_drift, model_feature_pollution`

### Child findings

| id | impact | state_id | rule | raw_value | normalized_value | related_rows | downstream_risk |
| --- | --- | --- | --- | --- | --- | --- | --- |
| F0008 | medium | R9C::composition_total_pct | DOMAIN_PERCENT_RANGE | 104.5 |  | 9 | aggregation_distortion, model_feature_pollution, business_or_scientific_metric_drift |


</details>


<details open>
<summary>LOW | Missing or error-state risk in `composition_total_pct` | 1 findings</summary>

### Human summary

`composition_total_pct` contains missing values or explicit spreadsheet error states that may break downstream processing.

### Machine action hint

`resolve_missing_values_and_spreadsheet_errors_before_ingestion`

### Affected scope

- Affected columns: `composition_total_pct`
- Affected rows: `10`
- Downstream risks: `incomplete_record, pipeline_failure, silent_row_drop_or_formula_failure`

### Child findings

| id | impact | state_id | rule | raw_value | normalized_value | related_rows | downstream_risk |
| --- | --- | --- | --- | --- | --- | --- | --- |
| F0009 | low | R10C::composition_total_pct | MISSING_VALUE |  |  | 10 | incomplete_record, pipeline_failure, silent_row_drop_or_formula_failure |


</details>


## Flat Findings Appendix

| group_id | id | severity | state_id | rule | raw_value | normalized_value | related_rows | why |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| G001 | F0001 | high | R5C::density_g_cm3 | DOMAIN_NEGATIVE_DENSITY | -2.71 |  | 5 | Density-like column contains a negative value. |
| G002 | F0002 | high | R7C::temperature_C | DOMAIN_TEMPERATURE_RANGE | 99999 |  | 7 | Temperature-like value is outside a broad physical plausibility range. |
| G004 | F0003 | high | R8C::tensile_strength_MPa | EXCEL_ERROR_VALUE | #VALUE! |  | 8 | Cell contains an Excel-style error value. |
| G003 | F0004 | high | R6C::tensile_strength_MPa | MAGNITUDE_ANOMALY | 52600 |  | 6 | Value is near a power-of-ten jump relative to median 522; ratio approximately 100.766. |
| G001 | F0005 | high | R5C::density_g_cm3 | NUMERIC_OUTLIER | -2.71 |  | 5 | value is far from column median 2.7 using MAD threshold |
| G003 | F0006 | high | R6C::tensile_strength_MPa | NUMERIC_OUTLIER | 52600 |  | 6 | value is far from column median 522 using MAD threshold; value/median ratio is approximately 100.766 |
| G002 | F0007 | high | R7C::temperature_C | NUMERIC_OUTLIER | 99999 |  | 7 | value/median ratio is approximately 3999.96 |
| G005 | F0008 | medium | R9C::composition_total_pct | DOMAIN_PERCENT_RANGE | 104.5 |  | 9 | Percentage-like column is outside 0-100 range. |
| G006 | F0009 | low | R10C::composition_total_pct | MISSING_VALUE |  |  | 10 | Cell is empty or uses a missing-value marker. |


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
