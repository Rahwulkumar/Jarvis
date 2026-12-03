$ErrorActionPreference = 'Stop'
Set-Location (Split-Path $PSScriptRoot -Parent)
if (-not (Test-Path -LiteralPath '.venv\Scripts\python.exe')) {
    & py -3.11 -m venv .venv
    if ($LASTEXITCODE -ne 0) { throw 'Install 64-bit Python 3.11 and its Python Launcher first.' }
}
$requirementsHash = (Get-FileHash -LiteralPath 'requirements.txt' -Algorithm SHA256).Hash
$installedHash = if (Test-Path -LiteralPath '.venv\requirements.sha256') { (Get-Content -LiteralPath '.venv\requirements.sha256' -Raw).Trim() } else { '' }
if ($requirementsHash -ne $installedHash) {
    & .\.venv\Scripts\python.exe -m pip install -r requirements.txt
    if ($LASTEXITCODE -ne 0) { throw 'Dependency installation failed.' }
    Set-Content -LiteralPath '.venv\requirements.sha256' -Value $requirementsHash
}
& .\.venv\Scripts\python.exe -X utf8 jarvis.py
exit $LASTEXITCODE
