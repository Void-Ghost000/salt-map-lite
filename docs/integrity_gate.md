# SALT-MAP Lite v0.2 Integrity Gate

## Modes

### off

No integrity manifest is generated.

The analysis and reports behave like the ordinary v0.2 profile/evidence flow.

### warn

A deterministic integrity manifest and hash chain are generated.

If the integrity audit passes, the command exits successfully.

If the integrity audit fails:

- The formal Markdown report is retained.
- The formal JSON report is retained.
- Integrity diagnostic Markdown and JSON files are generated.
- The CLI returns exit code 1.

### enforce

A deterministic integrity manifest and hash chain are generated.

If the integrity audit passes, the formal reports are generated normally.

If the integrity audit fails:

- Formal Markdown and JSON reports are rejected.
- Integrity diagnostic Markdown and JSON files are generated.
- The CLI returns exit code 2.

## CLI examples

Warn mode:

```powershell
python .\salt_map_lite_v02.py `
    .\sample_data\bad_employee_lookup.csv `
    --integrity-mode warn `
    --out .\reports\warn.md `
    --json-out .\reports\warn.json
```

Enforce mode:

```powershell
python .\salt_map_lite_v02.py `
    .\sample_data\bad_employee_lookup.csv `
    --integrity-mode enforce `
    --out .\reports\enforce.md `
    --json-out .\reports\enforce.json
```

Runner example:

```powershell
.\scripts\run_user_csv.ps1 `
    -InputPath .\sample_data\bad_employee_lookup.csv `
    -ProfilePath .\profiles\lookup_join.json `
    -IntegrityMode enforce
```

## What the chain covers

The generated manifest covers:

1. Profile identity and profile hash.
2. Input identity, input hash, shape, encoding, and delimiter.
3. Finding IDs and detector version.
4. Group IDs.
5. Finding-to-group membership and evidence-tree validation summary.

## Claim boundary

The gate verifies the declared generated manifest and its hash chain.

It does not record or prove the actual runtime execution path.

It does not prove semantic correctness, causality, original user intent, or that a generated hash is externally authoritative.
