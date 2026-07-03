# Windows Tooling Setup

This document describes the minimum Windows toolchain for SALT-MAP Lite.

## Required base tools

- Python 3.12
- Git
- Visual Studio Code
- VS Code Python extension
- VS Code Pylance extension

## Optional Python packages for MVP development

- pandas
- numpy
- pytest
- tabulate

SALT-MAP Lite v0.0 can run with Python standard library only, but these packages are useful for development and later phases.

## Check current tools

Run from the project root:

    .\scripts\check_tools.ps1

## Install base tools

Run from the project root:

    .\scripts\install_base_tools_windows.ps1

After installation, close and reopen PowerShell / VS Code.

Then run:

    .\scripts\check_tools.ps1

## Create Python virtual environment

Run from the project root:

    .\scripts\setup_python_env.ps1

Activate the virtual environment:

    .\.venv\Scripts\Activate.ps1

If PowerShell blocks activation, run once:

    Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser

Then activate again:

    .\.venv\Scripts\Activate.ps1

## Tooling boundary

Current MVP does not require:

- GPU
- Docker
- cloud database
- Excel add-in
- web server
- AI API
- OpenAI API
- local LLM
