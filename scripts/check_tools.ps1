$ErrorActionPreference = "Continue"

function Test-CommandExists {
    param([string]$Name)

    $cmd = Get-Command $Name -ErrorAction SilentlyContinue
    return $null -ne $cmd
}

function Show-Check {
    param(
        [string]$Name,
        [bool]$Ok,
        [string]$Detail = ""
    )

    if ($Ok) {
        Write-Host "[PASS] $Name $Detail" -ForegroundColor Green
    } else {
        Write-Host "[FAIL] $Name $Detail" -ForegroundColor Red
    }
}

Write-Host ""
Write-Host "SALT-MAP Lite Toolchain Check" -ForegroundColor Cyan
Write-Host "================================"
Write-Host ""

$hasWinget = Test-CommandExists "winget"
$hasPy = Test-CommandExists "py"
$hasPython = Test-CommandExists "python"
$hasGit = Test-CommandExists "git"
$hasCode = Test-CommandExists "code"

Show-Check "winget" $hasWinget
Show-Check "py launcher" $hasPy
Show-Check "python" $hasPython
Show-Check "git" $hasGit
Show-Check "VS Code CLI" $hasCode

Write-Host ""
Write-Host "Version details" -ForegroundColor Cyan
Write-Host "---------------"

if ($hasPy) {
    try { py --version } catch {}
    try { py -3.12 --version } catch { Write-Host "[WARN] py -3.12 not available" -ForegroundColor Yellow }
}

if ($hasPython) {
    try { python --version } catch {}
}

if ($hasGit) {
    try { git --version } catch {}
}

if ($hasCode) {
    try { code --version } catch {}
}

Write-Host ""
Write-Host "Project environment" -ForegroundColor Cyan
Write-Host "-------------------"

$venvPython = ".\.venv\Scripts\python.exe"
$hasVenv = Test-Path $venvPython
Show-Check ".venv" $hasVenv

if ($hasVenv) {
    try {
        & $venvPython --version
    } catch {}

    Write-Host ""
    Write-Host "Python package check inside .venv" -ForegroundColor Cyan
    Write-Host "---------------------------------"

    $packages = @("pandas", "numpy", "pytest", "tabulate", "openpyxl")

    foreach ($pkg in $packages) {
        $code = "import importlib.util; raise SystemExit(0 if importlib.util.find_spec('$pkg') else 1)"
        & $venvPython -c $code 2>$null
        $ok = $LASTEXITCODE -eq 0

        if ($pkg -eq "openpyxl") {
            Show-Check $pkg $ok "(optional for XLSX later)"
        } else {
            Show-Check $pkg $ok
        }
    }
} else {
    Write-Host "[INFO] .venv not found. Run scripts\setup_python_env.ps1 when ready." -ForegroundColor Yellow
}

Write-Host ""
Write-Host "SALT-MAP Lite check complete." -ForegroundColor Cyan
