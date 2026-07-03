param(
    [string]$InputPath = ".\input"
)

$ErrorActionPreference = "Stop"

Write-Host ""
Write-Host "SALT-MAP Lite v0.1a BYO CSV Drop-in Runner" -ForegroundColor Cyan
Write-Host "==========================================="
Write-Host ""

if (!(Test-Path ".\salt_map_lite_tree.py")) {
    throw "salt_map_lite_tree.py not found. Please run this from the project root."
}

New-Item -ItemType Directory -Force -Path ".\outputs" | Out-Null

$pythonCmd = "python"

if (Test-Path ".\.venv\Scripts\python.exe") {
    $pythonCmd = ".\.venv\Scripts\python.exe"
}

Write-Host "[PYTHON] $pythonCmd" -ForegroundColor Cyan
& $pythonCmd --version

$csvFiles = @()

if (Test-Path $InputPath -PathType Container) {
    $csvFiles = Get-ChildItem -Path $InputPath -Filter "*.csv" -File
}
elseif (Test-Path $InputPath -PathType Leaf) {
    $file = Get-Item $InputPath

    if ($file.Extension.ToLowerInvariant() -ne ".csv") {
        throw "Input file must be a .csv file: $InputPath"
    }

    $csvFiles = @($file)
}
else {
    throw "Input path does not exist: $InputPath"
}

if ($csvFiles.Count -eq 0) {
    throw "No CSV files found. Put your .csv files into .\input or pass a CSV path."
}

Write-Host ""
Write-Host "[FOUND] $($csvFiles.Count) CSV file(s)" -ForegroundColor Green

foreach ($file in $csvFiles) {
    $baseName = [System.IO.Path]::GetFileNameWithoutExtension($file.Name)
    $safeName = $baseName -replace '[^A-Za-z0-9._-]+', '_'

    $mdOut = ".\outputs\$($safeName)_tree_report.md"
    $jsonOut = ".\outputs\$($safeName)_tree_report.json"

    Write-Host ""
    Write-Host "[RUN] $($file.FullName)" -ForegroundColor Cyan

    & $pythonCmd .\salt_map_lite_tree.py $file.FullName --out $mdOut --json-out $jsonOut

    if ($LASTEXITCODE -ne 0) {
        throw "Analysis failed: $($file.FullName)"
    }

    if (!(Test-Path $mdOut)) {
        throw "Markdown report not generated: $mdOut"
    }

    if (!(Test-Path $jsonOut)) {
        throw "JSON report not generated: $jsonOut"
    }

    Write-Host "[OK Markdown] $mdOut" -ForegroundColor Green
    Write-Host "[OK JSON]     $jsonOut" -ForegroundColor Green
}

Write-Host ""
Write-Host "SALT-MAP Lite v0.1a BYO CSV Drop-in Demo PASS" -ForegroundColor Green
Write-Host ""
Write-Host "Reports generated in:"
Write-Host "  outputs\"
Write-Host ""
Write-Host "Open reports with:"
Write-Host "  code .\outputs"
