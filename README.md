# SALT-MAP Lite

SALT-MAP Lite is a local-first CSV consistency triage tool.

It scans CSV files for suspicious table states, groups low-level findings into root-cause trees, and generates:

- Markdown reports for humans
- JSON full trees for machines, AI tools, and data pipelines

Current positioning:

Local-first CSV consistency triage before lookup, join, reporting, or AI ingestion.

## Quick Try With Your Own CSV

You can test SALT-MAP Lite with your own CSV files locally.

1. Put one or more `.csv` files into:

       input/

2. Run:

       .\scripts\run_user_csv.ps1

3. Reports will be generated into:

       outputs/

Each CSV produces:

- `<name>_tree_report.md` for human review
- `<name>_tree_report.json` for machines, AI tools, or data pipelines

This workflow runs locally. No cloud upload is performed.

## Status

Current version: v0.1a

Engineering status:

- v0.0 flat CSV report: PASS
- v0.1 root-cause tree report: PASS
- v0.1a structural polish: PASS
- v0.1a BYO CSV drop-in demo: PASS

## What problem does it target?

Many spreadsheet and CSV failures are not loud formula errors.

They are silent data inconsistencies:

- `00123` versus `123`
- `EMP-001` versus `EMP-001 `
- numbers stored as text
- dirty whitespace
- duplicated normalized keys
- missing values
- `#N/A` or `#VALUE!` values
- numeric outliers
- suspicious magnitude shifts
- simple total mismatches

Humans may visually tolerate these differences.

Lookup, join, deduplication, reporting pipelines, and AI ingestion often do not.

## Quick demo with sample data

Run:

    .\scripts\run_demo.ps1

This generates sample reports in:

    reports/

## Try your own CSV

Put one or more `.csv` files into:

    input/

Then run:

    .\scripts\run_user_csv.ps1

Reports will be generated into:

    outputs/

Each CSV produces:

- `<name>_tree_report.md`
- `<name>_tree_report.json`

You can also run one file directly:

    .\scripts\run_user_csv.ps1 .\input\your_file.csv

## Manual usage

Flat v0.0 report:

    python .\salt_map_lite.py .\sample_data\bad_employee_lookup.csv --out .\reports\bad_employee_lookup_report.md

Root-cause tree v0.1a report:

    python .\salt_map_lite_tree.py .\sample_data\bad_employee_lookup.csv --out .\reports\bad_employee_lookup_tree_report.md --json-out .\reports\bad_employee_lookup_tree_report.json

## Report types

### Markdown report

The Markdown report is designed for human review.

It includes:

- summary
- root-cause group summary
- collapsible root-cause tree
- child findings
- flat findings appendix
- claim boundary
- missing evidence

### JSON full tree

The JSON report is designed for machines, AI tools, and pipelines.

It includes:

- groups
- findings
- state IDs
- raw values
- normalized values
- related rows
- downstream risks
- evidence tier
- machine action hints

## Current checks

v0.1a includes built-in checks for:

- missing values
- Excel-style error values
- dirty text
- leading-zero key risk
- normalized duplicate keys
- duplicate key candidates
- column type mixing
- numeric outliers
- magnitude anomalies
- simple domain checks
- simple arithmetic mismatch

## Claim boundary

SALT-MAP Lite identifies suspicious rows, cells, columns, values, and grouped root-cause risks.

It does not identify the original user action without before/after files or action logs.

It is a triage map, not final proof.

## What it does not do yet

SALT-MAP Lite v0.1a does not support:

- XLSX workbook parsing
- Excel formula recalculation
- formula dependency graph analysis
- before/after diff attribution
- original user action attribution
- automatic repair
- cloud upload
- Excel add-in workflow
- full SALT replay or counterfactual ablation

## Privacy

SALT-MAP Lite runs locally.

Your CSV stays on your machine unless you choose to share it.

## Development

Install dependencies:

    pip install -r requirements.txt

Run tests:

    python -m pytest -q

Run demo:

    .\scripts\run_demo.ps1

Run BYO CSV demo:

    .\scripts\run_user_csv.ps1

## Project relationship

SALT-MAP Lite is a vertical MVP derived from the SALT / HSRAG-SAIT causal-state mapping direction.

It is not HSRAG core.

## License

Apache-2.0

## SALT-MAP Lite v0.2 Quick Try

### 60-second local run

Put one or more CSV files in:

```text
input/
```

Then run:

```powershell
.\scripts\run_user_csv.ps1
```

Reports are written to:

```text
outputs/
```

Open them with:

```powershell
code .\outputs
```

### Run one specific CSV

```powershell
.\scripts\run_user_csv.ps1 `
    -InputPath .\sample_data\bad_employee_lookup.csv
```

### Optional semantic profile

```powershell
.\scripts\run_user_csv.ps1 `
    -InputPath .\sample_data\bad_employee_lookup.csv `
    -ProfilePath .\profiles\lookup_join.json
```

Available built-in profiles:

- `profiles/default.json`
- `profiles/lookup_join.json`
- `profiles/ordered_ai_classification.json`

The Markdown report starts with what to inspect first.

The JSON report retains the complete evidence tree and machine-readable metadata.

See `docs/v0.2_scope.md` for the exact capability and claim boundary.

## Optional Integrity Gate

SALT-MAP Lite v0.2 supports three integrity modes:

- `off`: no integrity manifest.
- `warn`: retain formal reports and emit diagnostics if integrity fails.
- `enforce`: reject formal reports and emit diagnostics if integrity fails.

Run with warn mode:

```powershell
.\scripts\run_user_csv.ps1 `
    -InputPath .\sample_data\bad_employee_lookup.csv `
    -IntegrityMode warn
```

Run with enforce mode and an explicit profile:

```powershell
.\scripts\run_user_csv.ps1 `
    -InputPath .\sample_data\bad_employee_lookup.csv `
    -ProfilePath .\profiles\lookup_join.json `
    -IntegrityMode enforce
```

The integrity chain verifies the declared generated manifest and hash-chain consistency.

It does not prove the actual runtime execution path, semantic correctness, or causality.

See `docs/integrity_gate.md` for the exact mode and claim contract.
