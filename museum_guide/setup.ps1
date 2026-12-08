# Windows setup (PowerShell 5.1 or 7): creates .venv and installs dependencies.
# Run from the project folder:
#   powershell -ExecutionPolicy Bypass -File setup.ps1          full install (falls back to lite if it fails)
#   powershell -ExecutionPolicy Bypass -File setup.ps1 -Lite    lightweight install, offline LSA embeddings only
# No need to "activate" the environment afterwards - use .venv\Scripts\python.exe directly (avoids the
# "running scripts is disabled on this system" error).
param([switch]$Lite)
Set-Location $PSScriptRoot
$py = $null
foreach ($c in @("python", "py")) { if (Get-Command $c -ErrorAction SilentlyContinue) { $py = $c; break } }
if (-not $py) { Write-Host "Python 3.10+ not found. Install it from python.org and tick 'Add python.exe to PATH'."; exit 1 }
& $py -m venv .venv
if ($LASTEXITCODE -ne 0) { Write-Host "Could not create the virtual environment."; exit 1 }
$venvPy = Join-Path $PSScriptRoot ".venv\Scripts\python.exe"
& $venvPy -m pip install --upgrade pip
if ($Lite) {
    & $venvPy -m pip install -r requirements-lite.txt
} else {
    & $venvPy -m pip install -r requirements.txt
    if ($LASTEXITCODE -ne 0) {
        Write-Host "Full install failed - falling back to the lightweight install."
        & $venvPy -m pip install -r requirements-lite.txt
    }
}
Write-Host ""
Write-Host "Setup finished. Next:"
Write-Host "  .venv\Scripts\python.exe chat.py --visitor alice --trace"
Write-Host "  powershell -ExecutionPolicy Bypass -File scripts\run_all.ps1"
