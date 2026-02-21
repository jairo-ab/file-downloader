$ErrorActionPreference = "Stop"

if (-not (Test-Path ".venv\Scripts\python.exe")) {
    Write-Host "Ambiente virtual nao encontrado (.venv)."
    Write-Host "Crie e instale dependencias primeiro:"
    Write-Host "python -m venv .venv"
    Write-Host ".\.venv\Scripts\Activate.ps1"
    Write-Host "python -m pip install -r requirements.txt"
    exit 1
}

.\.venv\Scripts\python.exe -m PyInstaller `
    --noconfirm `
    --onefile `
    --windowed `
    --name "file-downloader" `
    src/main.py

Write-Host "Build concluido. Executavel em: dist\file-downloader.exe"