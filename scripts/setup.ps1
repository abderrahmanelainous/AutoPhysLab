param([string]$Python="python")
$ErrorActionPreference="Stop"
Set-Location (Join-Path $PSScriptRoot "..")
& $Python scripts/check_environment.py
if (!(Test-Path .venv/Scripts/python.exe)) { & $Python -m venv --system-site-packages .venv }
& .venv/Scripts/python.exe -m pip install -r requirements.txt
if ($LASTEXITCODE) { exit $LASTEXITCODE }
Set-Location frontend
npm.cmd ci
if ($LASTEXITCODE) { exit $LASTEXITCODE }
npm.cmd run build
