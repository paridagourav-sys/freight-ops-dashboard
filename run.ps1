$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot

if (-not (Test-Path .venv)) {
    Write-Host "Creating .venv ..."
    if (Get-Command py -ErrorAction SilentlyContinue) {
        try { py -3.11 -m venv .venv } catch { py -3 -m venv .venv }
    } else {
        python -m venv .venv
    }
}

Write-Host "Installing dependencies ..."
& .\.venv\Scripts\python.exe -m pip install -q --upgrade pip
& .\.venv\Scripts\python.exe -m pip install -q -r requirements.txt

Write-Host "Starting Streamlit on http://localhost:8501 ..."
& .\.venv\Scripts\streamlit.exe run app.py
