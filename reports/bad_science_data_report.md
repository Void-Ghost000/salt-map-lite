# SALT-MAP Lite Report

## Summary

- Version: `0.0.0`
- Generated at: `2026-07-03T09:15:44`
- Input file: `sample_data\bad_science_data.csv`
- Encoding: `utf-8-sig`
- Delimiter: `,`
- Rows scanned: `10`
- Columns scanned: `5`
- Findings: `9`
- High severity: `7`
- Medium severity: `1`
- Low severity: `1`
- Evidence tier: `suspect_localization_only`

## Top Suspicious Rows

| CSV row | score | columns | rules |
| --- | --- | --- | --- |
| 5 | 6 | density_g_cm3 | DOMAIN_NEGATIVE_DENSITY, NUMERIC_OUTLIER |
| 6 | 6 | tensile_strength_MPa | MAGNITUDE_ANOMALY, NUMERIC_OUTLIER |
| 7 | 6 | temperature_C | DOMAIN_TEMPERATURE_RANGE, NUMERIC_OUTLIER |
| 8 | 3 | tensile_strength_MPa | EXCEL_ERROR_VALUE |
| 9 | 2 | composition_total_pct | DOMAIN_PERCENT_RANGE |
| 10 | 1 | composition_total_pct | MISSING_VALUE |


## Suspicious Columns

| column | score | finding_count | rules |
| --- | --- | --- | --- |
| tensile_strength_MPa | 9 | 3 | EXCEL_ERROR_VALUE, MAGNITUDE_ANOMALY, NUMERIC_OUTLIER |
| density_g_cm3 | 6 | 2 | DOMAIN_NEGATIVE_DENSITY, NUMERIC_OUTLIER |
| temperature_C | 6 | 2 | DOMAIN_TEMPERATURE_RANGE, NUMERIC_OUTLIER |
| composition_total_pct | 3 | 2 | DOMAIN_PERCENT_RANGE, MISSING_VALUE |


## Rule Counts

| rule_id | count |
| --- | --- |
| NUMERIC_OUTLIER | 3 |
| DOMAIN_NEGATIVE_DENSITY | 1 |
| DOMAIN_PERCENT_RANGE | 1 |
| DOMAIN_TEMPERATURE_RANGE | 1 |
| EXCEL_ERROR_VALUE | 1 |
| MAGNITUDE_ANOMALY | 1 |
| MISSING_VALUE | 1 |


## Findings

| # | severity | score | location | rule | value | why suspicious | possible cause |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | high | 3 | R5C::density_g_cm3 | DOMAIN_NEGATIVE_DENSITY | -2.71 | Density-like column contains a negative value. | Sign error, pasted wrong field, unit mismatch, or invalid experimental record. |
| 2 | high | 3 | R7C::temperature_C | DOMAIN_TEMPERATURE_RANGE | 99999 | Temperature-like value is outside a broad physical plausibility range. | Unit mismatch, extra digits, copied wrong column, or sensor/export error. |
| 3 | high | 3 | R8C::tensile_strength_MPa | EXCEL_ERROR_VALUE | #VALUE! | Cell contains an Excel-style error value. | Broken formula, lookup failure, range mismatch, invalid operation, or upstream dirty value. |
| 4 | high | 3 | R6C::tensile_strength_MPa | MAGNITUDE_ANOMALY | 52600 | Value is near a power-of-ten jump relative to median 522; ratio approximately 100.766. | Possible extra zero, missing zero, unit mismatch, decimal shift, or scale conversion error. |
| 5 | high | 3 | R5C::density_g_cm3 | NUMERIC_OUTLIER | -2.71 | value is far from column median 2.7 using MAD threshold | Extra zero, unit mismatch, wrong paste, wrong row alignment, or true rare event requiring review. |
| 6 | high | 3 | R6C::tensile_strength_MPa | NUMERIC_OUTLIER | 52600 | value is far from column median 522 using MAD threshold; value/median ratio is approximately 100.766 | Extra zero, unit mismatch, wrong paste, wrong row alignment, or true rare event requiring review. |
| 7 | high | 3 | R7C::temperature_C | NUMERIC_OUTLIER | 99999 | value/median ratio is approximately 3999.96 | Extra zero, unit mismatch, wrong paste, wrong row alignment, or true rare event requiring review. |
| 8 | medium | 2 | R9C::composition_total_pct | DOMAIN_PERCENT_RANGE | 104.5 | Percentage-like column is outside 0-100 range. | Composition total mismatch, unit mismatch, or percentage/fraction confusion. |
| 9 | low | 1 | R10C::composition_total_pct | MISSING_VALUE |  | Cell is empty or uses a missing-value marker. | Missing input, incomplete paste, export truncation, or intentionally blank value. |


## Column Profiles

| column | non_empty | empty | errors | numeric | text | numeric_ratio | unique |
| --- | --- | --- | --- | --- | --- | --- | --- |
| sample_id | 10 | 0 | 0 | 0 | 10 | 0.00 | 10 |
| density_g_cm3 | 10 | 0 | 0 | 10 | 0 | 1.00 | 7 |
| tensile_strength_MPa | 10 | 0 | 1 | 9 | 0 | 0.90 | 10 |
| temperature_C | 10 | 0 | 0 | 10 | 0 | 1.00 | 2 |
| composition_total_pct | 9 | 1 | 0 | 9 | 0 | 1.00 | 3 |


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
