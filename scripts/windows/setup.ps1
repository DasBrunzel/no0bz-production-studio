# Setup: legt NUR die projekteigene .venv an. Kein Eingriff in ComfyUI/Conda.
# Optional: -PythonVersion 3.12 (Standard: py -3, also das neueste installierte Python)
param([string]$PythonVersion = "3")
$ErrorActionPreference = "Stop"
$Root = (Resolve-Path (Join-Path $PSScriptRoot "..\..")).Path
$venvDir = Join-Path $Root ".venv"
$venvPy = Join-Path $venvDir "Scripts\python.exe"

if (Test-Path $venvPy) {
  Write-Host ".venv existiert bereits - nichts geaendert. ($(& $venvPy --version 2>&1))"
}
else {
  if (Test-Path $venvDir) {
    Write-Host "FEHLER: $venvDir existiert, enthaelt aber keinen Interpreter (unvollstaendige venv)."
    Write-Host "Bitte den Ordner selbst pruefen/entfernen; das Skript loescht nichts."
    exit 1
  }
  if (-not (Get-Command py -ErrorAction SilentlyContinue)) {
    Write-Host "FEHLER: Python-Launcher 'py' nicht gefunden. Installation: winget install --id Python.Python.3.12 -e"
    exit 1
  }
  Write-Host "Lege .venv an (py -$PythonVersion) ..."
  & py "-$PythonVersion" -m venv $venvDir
  if ($LASTEXITCODE -ne 0) { Write-Host "FEHLER: venv-Erstellung fehlgeschlagen (Exit $LASTEXITCODE)"; exit 1 }
  Write-Host "OK: $(& $venvPy --version 2>&1)"
}

$local = Join-Path $Root "config\local.toml"
if (-not (Test-Path $local)) {
  Copy-Item (Join-Path $Root "config\local.example.toml") $local
  Write-Host "config\local.toml aus Vorlage erstellt - bitte Pfade eintragen."
}
Write-Host "Oberflaeche: $venvPy -m pip install -r requirements-ui.txt (danach scripts\windows\start.ps1)"
Write-Host "Optional: requirements-classify.txt (Bilderkennung), requirements-qc.txt (Gesichtsmetrik)."
exit 0
