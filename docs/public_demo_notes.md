# Public Demo Notes

SALT-MAP Lite v0.0 is currently a public demo candidate.

## What this demo proves

This demo proves that the tool can:

- read CSV files
- scan table states with built-in checks
- localize suspicious rows, cells, columns, and key risks
- classify findings as High, Medium, or Low
- generate Markdown incident reports
- fail loudly when required inputs are missing

## What this demo does not prove

This demo does not prove:

- real-world market demand
- payment willingness
- low false-positive rate on arbitrary spreadsheets
- support for XLSX workbook semantics
- formula recalculation
- before/after diff attribution
- original user action attribution
- replacement for spreadsheet audit or accounting review

## Demo cases

### bad_sales.csv

Business table sample.

Intended risks:

- suspicious unit price magnitude
- arithmetic mismatch between quantity, unit_price, and total
- missing value
- Excel-style error value
- dirty customer ID text

### bad_employee_lookup.csv

Lookup/key alignment sample.

Intended risks:

- leading-zero ID risk
- normalized duplicate key risk
- dirty key text
- missing hours
- Excel-style #N/A value
- hours outside typical daily range

### bad_science_data.csv

Scientific/materials data sample.

Intended risks:

- negative density
- extreme temperature
- percentage outside 0 to 100
- large magnitude anomaly
- Excel-style error value
- missing composition total

## Feedback questions

When showing this demo to a real user, ask:

1. Is the report understandable?
2. Which finding is actually useful?
3. Which finding is noise?
4. Would this save you time when debugging a CSV or Excel export?
5. What would you want next: XLSX support, lookup diagnosis, formula range checks, or before/after diff?

## Safe public wording

SALT-MAP Lite flags suspicious table states and generates a local Markdown triage report.

## Unsafe public wording

Avoid saying:

- it finds the true root cause
- it proves who made the mistake
- it replaces spreadsheet audit
- it fixes Excel files automatically
- it supports arbitrary XLSX workbooks
