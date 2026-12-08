# Regenerates ALL evidence on the machine it is run on (tests, transcripts, probes). Windows PowerShell 5.1 / 7.
# Run from the project folder:   powershell -ExecutionPolicy Bypass -File scripts\run_all.ps1
Set-Location (Split-Path -Parent $PSScriptRoot)
$venvPy = Join-Path (Get-Location) ".venv\Scripts\python.exe"
if ($env:PYTHON) { $py = $env:PYTHON }
elseif (Test-Path $venvPy) { $py = $venvPy }
elseif (Get-Command python -ErrorAction SilentlyContinue) { $py = "python" }
elseif (Get-Command py -ErrorAction SilentlyContinue) { $py = "py" }
else { Write-Host "Python not found - run setup.ps1 first."; exit 1 }
$env:PYTHONPATH = "src"
$env:PYTHONIOENCODING = "utf-8"
New-Item -ItemType Directory -Force evidence | Out-Null

(& $py --version 2>&1 | Out-String).Trim() | Set-Content -Encoding ascii evidence\environment.txt
& $py -m pip freeze | Select-String -Pattern "faiss|numpy|scikit-learn|sentence|torch|pytest" |
    ForEach-Object { $_.Line } | Add-Content -Encoding ascii evidence\environment.txt

# cmd redirection keeps the output file UTF-8 (Tee-Object would write UTF-16 in Windows PowerShell 5.1)
cmd /c "`"$py`" -m pytest tests -v --junitxml=evidence/pytest_junit.xml > evidence\pytest_output.txt 2>&1"
$testExit = $LASTEXITCODE
Get-Content evidence\pytest_output.txt -Tail 6

& $py scripts\run_scenarios.py
& $py scripts\probe_limitations.py
& $py scripts\probe_dialogue_edges.py
Write-Host "Evidence regenerated in .\evidence"
exit $testExit
