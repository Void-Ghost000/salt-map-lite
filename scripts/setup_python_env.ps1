$ErrorActionPreference = "Stop"

if (!(Test-Path ".\README.md")) {
    throw "請先 cd 到 salt-map-lite 專案根目錄再執行。"
}

if (!(Get-Command python -ErrorAction SilentlyContinue)) {
    throw "python not found. Please install Python first."
}

Write-Host "[PYTHON] Using python" -ForegroundColor Cyan
python --version

if (Test-Path ".\.venv") {
    if (!(Test-Path ".\.venv\Scripts\python.exe")) {
        Write-Host "[CLEAN] Broken .venv detected. Removing it..." -ForegroundColor Yellow
        Remove-Item ".\.venv" -Recurse -Force
    }
}

if (!(Test-Path ".\.venv")) {
    Write-Host "[CREATE] .venv" -ForegroundColor Cyan
    python -m venv .venv
} else {
    Write-Host "[SKIP] .venv already exists." -ForegroundColor Green
}

$venvPython = ".\.venv\Scripts\python.exe"

if (!(Test-Path $venvPython)) {
    throw ".venv python not found: $venvPython"
}

Write-Host "[VERSION]" -ForegroundColor Cyan
& $venvPython --version

Write-Host "[UPGRADE] pip" -ForegroundColor Cyan
& $venvPython -m pip install --upgrade pip

Write-Host "[INSTALL] MVP dev packages" -ForegroundColor Cyan
& $venvPython -m pip install pandas numpy pytest tabulate

Write-Host "[FREEZE] requirements.txt" -ForegroundColor Cyan
& $venvPython -m pip freeze > requirements.txt

Write-Host ""
Write-Host "Python environment setup complete." -ForegroundColor Green
Write-Host ""
Write-Host "Activate with:"
Write-Host ".\.venv\Scripts\Activate.ps1"
Write-Host ""
Write-Host "Then check again:"
Write-Host ".\scripts\check_tools.ps1"
