$ErrorActionPreference = 'Stop'
Set-Location (Split-Path $PSScriptRoot -Parent)
if (-not (Test-Path -LiteralPath '.venv\Scripts\python.exe')) {
    & py -3.11 -m venv .venv
    if ($LASTEXITCODE -ne 0) { throw 'Install 64-bit Python 3.11 first.' }
}
$ErrorActionPreference = 'Continue' # Native tools use stderr for normal progress.
& .\.venv\Scripts\python.exe -m pip --disable-pip-version-check install -r requirements-build.txt
if ($LASTEXITCODE -ne 0) { throw 'Build dependency installation failed.' }
& .\.venv\Scripts\python.exe -m PyInstaller --noconfirm --windowed --onedir --name Jarvis --icon vendor\nimva\nimva.ico --add-data 'vendor\nimva\assets;vendor\nimva\assets' --add-data 'vendor\nimva\nimva.ico;vendor\nimva' --add-data 'vendor\nimva\LICENSE;vendor\nimva' --add-data 'vendor\nimva\THIRD_PARTY_NOTICES.md;vendor\nimva' --collect-all sherpa_onnx --collect-all _sounddevice_data --collect-submodules pynput jarvis.py
if ($LASTEXITCODE -ne 0) { throw 'Executable build failed.' }
Copy-Item -LiteralPath 'browser-extension' -Destination 'dist\Jarvis\browser-extension' -Recurse -Force -ErrorAction Stop
Write-Host 'Built dist\Jarvis\Jarvis.exe. Keep the complete dist\Jarvis folder together.'
