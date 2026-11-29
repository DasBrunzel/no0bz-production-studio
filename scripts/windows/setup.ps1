# Setup (FUNKTIONIERT teilweise): legt NUR die projekteigene .venv an. Kein Eingriff in ComfyUI/Conda.
$ErrorActionPreference = "Stop"
$Root = (Resolve-Path (Join-Path $PSScriptRoot "..\..")).Path
$venvDir = Join-Path $Root ".venv"
if (Test-Path $venvDir) { Write-Host ".venv existiert bereits - nichts geaendert." }
else {
  Write-Host "Lege .venv an (py -3) ..."
  py -3 -m venv $venvDir
  if ($LASTEXITCODE -ne 0) { Write-Error "venv-Erstellung fehlgeschlagen"; exit 1 }
  Write-Host "OK: $(& (Join-Path $venvDir 'Scripts\python.exe') --version)"
}
$local = Join-Path $Root "config\local.toml"
if (-not (Test-Path $local)) { Copy-Item (Join-Path $Root "config\local.example.toml") $local; Write-Host "config\local.toml aus Vorlage erstellt - bitte Pfade eintragen." }
Write-Host "Hinweis: Projekt-Abhaengigkeiten sind noch nicht definiert (spaetere Phase)."
