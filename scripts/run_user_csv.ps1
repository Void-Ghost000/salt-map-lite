param(
    [string]$InputPath = ".\input",
    [string]$ProfilePath = ""
)

$ErrorActionPreference = "Stop"

Write-Host ""
Write-Host "SALT-MAP Lite v0.2 BYO CSV Runner" -ForegroundColor Cyan
Write-Host "================================="
Write-Host ""

if (!(Test-Path ".\salt_map_lite_v02.py" -PathType Leaf)) {
    throw "salt_map_lite_v02.py not found. Run this script from the project root."
}

$pythonCmd = "python"

if (Test-Path ".\.venv\Scripts\python.exe" -PathType Leaf) {
    $pythonCmd = ".\.venv\Scripts\python.exe"
}

Write-Host "[PYTHON] $pythonCmd" -ForegroundColor Cyan
& $pythonCmd --version

if ($LASTEXITCODE -ne 0) {
    throw "Python could not be started."
}

$resolvedProfilePath = $null

if (![string]::IsNullOrWhiteSpace($ProfilePath)) {
    if (!(Test-Path $ProfilePath -PathType Leaf)) {
        throw "Profile file does not exist: $ProfilePath"
    }

    if ([System.IO.Path]::GetExtension($ProfilePath).ToLowerInvariant() -ne ".json") {
        throw "Profile file must be JSON: $ProfilePath"
    }

    $resolvedProfilePath = (Resolve-Path $ProfilePath).Path

    Write-Host "[PROFILE] $resolvedProfilePath" -ForegroundColor Cyan
}
else {
    Write-Host "[PROFILE] profiles/default.json" -ForegroundColor Cyan
}

$csvFiles = @()

if (Test-Path $InputPath -PathType Container) {
    $csvFiles = @(
        Get-ChildItem `
            -Path $InputPath `
            -Filter "*.csv" `
            -File |
        Sort-Object Name
    )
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
    throw "No CSV files found. Put CSV files in .\input or pass -InputPath."
}

New-Item `
    -ItemType Directory `
    -Force `
    -Path ".\outputs" |
    Out-Null

Write-Host ""
Write-Host "[FOUND] $($csvFiles.Count) CSV file(s)" -ForegroundColor Green

foreach ($file in $csvFiles) {
    $baseName = [System.IO.Path]::GetFileNameWithoutExtension($file.Name)
    $safeName = $baseName -replace '[^A-Za-z0-9._-]+', '_'

    $mdOut = ".\outputs\$($safeName)_v02_report.md"
    $jsonOut = ".\outputs\$($safeName)_v02_report.json"

    Write-Host ""
    Write-Host "[RUN] $($file.FullName)" -ForegroundColor Cyan

    $pythonArgs = @(
        ".\salt_map_lite_v02.py",
        $file.FullName,
        "--out",
        $mdOut,
        "--json-out",
        $jsonOut
    )

    if ($null -ne $resolvedProfilePath) {
        $pythonArgs += @(
            "--profile",
            $resolvedProfilePath
        )
    }

    & $pythonCmd @pythonArgs

    if ($LASTEXITCODE -ne 0) {
        throw "Analysis failed: $($file.FullName)"
    }

    if (!(Test-Path $mdOut -PathType Leaf)) {
        throw "Markdown report was not generated: $mdOut"
    }

    if (!(Test-Path $jsonOut -PathType Leaf)) {
        throw "JSON report was not generated: $jsonOut"
    }

    Write-Host "[OK Markdown] $mdOut" -ForegroundColor Green
    Write-Host "[OK JSON]     $jsonOut" -ForegroundColor Green
}

Write-Host ""
Write-Host "SALT-MAP Lite v0.2 BYO CSV Demo PASS" -ForegroundColor Green
Write-Host ""
Write-Host "Reports generated in:"
Write-Host "  outputs\"
Write-Host ""
Write-Host "Open reports with:"
Write-Host "  code .\outputs"
