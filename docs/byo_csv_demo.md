# BYO CSV Drop-in Demo

SALT-MAP Lite v0.1a supports a local drop-in workflow.

## Goal

Let users test their own CSV files locally.

## Workflow

1. Put one or more `.csv` files into:

   input/

2. Run:

   .\scripts\run_user_csv.ps1

3. Reports are generated into:

   outputs/

Each input CSV produces:

- `<name>_tree_report.md`
- `<name>_tree_report.json`

## Run one specific CSV

You can also run:

    .\scripts\run_user_csv.ps1 .\input\your_file.csv

## Claim boundary

This tool identifies suspicious rows, cells, columns, values, and grouped root-cause risks.

It does not identify the original edit/action without before/after files or action logs.

## Privacy

The CSV is processed locally.

No cloud upload is performed.
