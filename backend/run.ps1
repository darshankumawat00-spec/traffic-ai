Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

Set-Location -Path $PSScriptRoot

# Speed up Python startup and avoid extra .pyc / buffering overhead
$env:PYTHONDONTWRITEBYTECODE = "1"
$env:PYTHONUNBUFFERED = "1"

# Use your venv python if present, otherwise fall back to python
$venvPython = Join-Path $PSScriptRoot ".venv\Scripts\python.exe"
$pythonExe = if (Test-Path $venvPython) { $venvPython } else { "python" }

& $pythonExe -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --no-access-log