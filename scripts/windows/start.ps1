# Startet die lokale Studio-Oberflaeche (nur 127.0.0.1). ComfyUI wird NICHT gestartet.
$ErrorActionPreference = "Stop"
$root = Resolve-Path (Join-Path $PSScriptRoot "..\..")
$py = Join-Path $root ".venv\Scripts\python.exe"
if (-not (Test-Path $py)) { Write-Host "Keine .venv: zuerst scripts\windows\setup.ps1 ausfuehren." -ForegroundColor Red; exit 1 }
# Ohne stderr-Umleitung pruefen: PowerShell 5.1 bricht sonst mit NativeCommandError ab, bevor der Hinweis erscheint.
& $py -c "import importlib.util as u, sys; sys.exit(any(u.find_spec(m) is None for m in ('fastapi', 'uvicorn', 'PIL')))"
if ($LASTEXITCODE -ne 0) { Write-Host "Fehlende Pakete: $py -m pip install -r requirements-ui.txt" -ForegroundColor Red; exit 1 }
$env:PYTHONPATH = Join-Path $root "src"
Set-Location $root
$port = & $py -c "from no0bz_production_studio.config import load_settings; print(load_settings().ui_port)"
Write-Host "Studio-Oberflaeche: http://127.0.0.1:$port  (Beenden mit Strg+C)"
& $py -m no0bz_production_studio.ui.app
