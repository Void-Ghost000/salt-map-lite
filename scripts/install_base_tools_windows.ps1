$ErrorActionPreference = "Stop"

function Require-Winget {
    if (!(Get-Command winget -ErrorAction SilentlyContinue)) {
        throw "winget not found. Please install App Installer from Microsoft Store, or install Python/Git/VS Code manually."
    }
}

function Install-PackageIfMissing {
    param(
        [string]$CommandName,
        [string]$WingetId,
        [string]$DisplayName
    )

    if (Get-Command $CommandName -ErrorAction SilentlyContinue) {
        Write-Host "[SKIP] $DisplayName already exists." -ForegroundColor Green
        return
    }

    Write-Host "[INSTALL] $DisplayName via winget..." -ForegroundColor Cyan
    winget install -e --id $WingetId
}

Require-Winget

Install-PackageIfMissing -CommandName "py" -WingetId "Python.Python.3.12" -DisplayName "Python 3.12"
Install-PackageIfMissing -CommandName "git" -WingetId "Git.Git" -DisplayName "Git"
Install-PackageIfMissing -CommandName "code" -WingetId "Microsoft.VisualStudioCode" -DisplayName "Visual Studio Code"

if (Get-Command code -ErrorAction SilentlyContinue) {
    Write-Host "[INSTALL] VS Code Python extensions..." -ForegroundColor Cyan
    code --install-extension ms-python.python
    code --install-extension ms-python.vscode-pylance
}

Write-Host ""
Write-Host "Base tool installation complete." -ForegroundColor Green
Write-Host "Close and reopen PowerShell / VS Code, then run:"
Write-Host ".\scripts\check_tools.ps1"
