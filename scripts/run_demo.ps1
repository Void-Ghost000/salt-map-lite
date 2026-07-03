$ErrorActionPreference = "Stop"

Write-Host ""
Write-Host "SALT-MAP Lite v0.1a Demo Runner" -ForegroundColor Cyan
Write-Host "================================"
Write-Host ""

if (!(Test-Path ".\salt_map_lite.py")) {
    throw "salt_map_lite.py not found. Please run this from the project root."
}

if (!(Test-Path ".\salt_map_lite_tree.py")) {
    throw "salt_map_lite_tree.py not found. Please run this from the project root."
}

$pythonCmd = "python"

if (Test-Path ".\.venv\Scripts\python.exe") {
    $pythonCmd = ".\.venv\Scripts\python.exe"
}

Write-Host "[PYTHON] $pythonCmd" -ForegroundColor Cyan
& $pythonCmd --version

$cases = @(
    @{
        Name = "bad_sales"
        Input = ".\sample_data\bad_sales.csv"
        V00Markdown = ".\reports\bad_sales_report.md"
        V01Markdown = ".\reports\bad_sales_tree_report.md"
        V01Json = ".\reports\bad_sales_tree_report.json"
    },
    @{
        Name = "bad_employee_lookup"
        Input = ".\sample_data\bad_employee_lookup.csv"
        V00Markdown = ".\reports\bad_employee_lookup_report.md"
        V01Markdown = ".\reports\bad_employee_lookup_tree_report.md"
        V01Json = ".\reports\bad_employee_lookup_tree_report.json"
    },
    @{
        Name = "bad_science_data"
        Input = ".\sample_data\bad_science_data.csv"
        V00Markdown = ".\reports\bad_science_data_report.md"
        V01Markdown = ".\reports\bad_science_data_tree_report.md"
        V01Json = ".\reports\bad_science_data_tree_report.json"
    }
)

foreach ($case in $cases) {
    if (!(Test-Path $case.Input)) {
        throw "Missing sample file: $($case.Input)"
    }

    Write-Host ""
    Write-Host "[RUN v0.0 flat report] $($case.Name)" -ForegroundColor Cyan
    & $pythonCmd .\salt_map_lite.py $case.Input --out $case.V00Markdown

    if ($LASTEXITCODE -ne 0) {
        throw "v0.0 demo failed: $($case.Name)"
    }

    if (!(Test-Path $case.V00Markdown)) {
        throw "v0.0 report not found: $($case.V00Markdown)"
    }

    Write-Host "[OK v0.0] $($case.V00Markdown)" -ForegroundColor Green

    Write-Host ""
    Write-Host "[RUN v0.1a root-cause tree] $($case.Name)" -ForegroundColor Cyan
    & $pythonCmd .\salt_map_lite_tree.py $case.Input --out $case.V01Markdown --json-out $case.V01Json

    if ($LASTEXITCODE -ne 0) {
        throw "v0.1a demo failed: $($case.Name)"
    }

    if (!(Test-Path $case.V01Markdown)) {
        throw "v0.1a Markdown report not found: $($case.V01Markdown)"
    }

    if (!(Test-Path $case.V01Json)) {
        throw "v0.1a JSON report not found: $($case.V01Json)"
    }

    Write-Host "[OK v0.1a Markdown] $($case.V01Markdown)" -ForegroundColor Green
    Write-Host "[OK v0.1a JSON]     $($case.V01Json)" -ForegroundColor Green
}

Write-Host ""
Write-Host "SALT-MAP Lite v0.1a public demo PASS" -ForegroundColor Green
Write-Host ""
Write-Host "Generated v0.0 flat reports:"
Write-Host "  reports\bad_sales_report.md"
Write-Host "  reports\bad_employee_lookup_report.md"
Write-Host "  reports\bad_science_data_report.md"
Write-Host ""
Write-Host "Generated v0.1a root-cause tree reports:"
Write-Host "  reports\bad_sales_tree_report.md"
Write-Host "  reports\bad_employee_lookup_tree_report.md"
Write-Host "  reports\bad_science_data_tree_report.md"
Write-Host ""
Write-Host "Generated v0.1a JSON full trees:"
Write-Host "  reports\bad_sales_tree_report.json"
Write-Host "  reports\bad_employee_lookup_tree_report.json"
Write-Host "  reports\bad_science_data_tree_report.json"
Write-Host ""
Write-Host "Open key reports:"
Write-Host "  code .\reports\bad_employee_lookup_tree_report.md"
Write-Host "  code .\reports\bad_employee_lookup_tree_report.json"
