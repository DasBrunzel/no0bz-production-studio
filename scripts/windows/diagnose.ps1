# Diagnose: liest nur, veraendert nichts.
$ErrorActionPreference = "Continue"
$Root = (Resolve-Path (Join-Path $PSScriptRoot "..\..")).Path
$problems = 0
Write-Host "== no0bz Production Studio (Reference Studio) - Diagnose (Windows) =="
Write-Host "Projekt: $Root"
$os = Get-CimInstance Win32_OperatingSystem
Write-Host "OS: $($os.Caption) $($os.Version)  Arch: $($os.OSArchitecture)"
Write-Host "PowerShell: $($PSVersionTable.PSVersion)"

if (Get-Command py -ErrorAction SilentlyContinue) {
  Write-Host "Python (py -3): $(& py -3 --version 2>&1)"
  Write-Host "Installierte Python-Versionen:"
  & py -0p 2>&1 | ForEach-Object { Write-Host "  $_" }
} else { Write-Host "Python: 'py' nicht gefunden"; $problems++ }

$venv = Join-Path $Root ".venv\Scripts\python.exe"
if (Test-Path $venv) { Write-Host "venv: $(& $venv --version 2>&1)" }
else { Write-Host "venv: nicht vorhanden (scripts\windows\setup.ps1)"; $problems++ }

if (Get-Command git -ErrorAction SilentlyContinue) {
  Write-Host "Git: $(git --version)  Branch: $(git -C $Root branch --show-current)"
} else { Write-Host "Git: nicht installiert"; $problems++ }
if (Get-Command gh -ErrorAction SilentlyContinue) { Write-Host "gh: $((gh --version | Select-Object -First 1))" } else { Write-Host "gh: nicht installiert" }
if (Get-Command node -ErrorAction SilentlyContinue) { Write-Host "Node.js: $(node --version)" } else { Write-Host "Node.js: nicht installiert (nur bei Bedarf)" }

if (Get-Command nvidia-smi -ErrorAction SilentlyContinue) {
  nvidia-smi --query-gpu=name,memory.total,driver_version --format=csv,noheader | ForEach-Object { Write-Host "GPU: $_" }
} else { Write-Host "GPU: nvidia-smi nicht verfuegbar" }

$cfg = Join-Path $Root "config\local.toml"
if (Test-Path $cfg) {
  Write-Host "config\local.toml: vorhanden"
  $line = Select-String -Path $cfg -Pattern '^\s*install_dir\s*=\s*"(.*)"' | Select-Object -First 1
  $dir = if ($line) { $line.Matches[0].Groups[1].Value } else { "" }
  if ($dir) {
    if (Test-Path (Join-Path $dir "main.py")) { Write-Host "ComfyUI install_dir: $dir (main.py gefunden)" }
    else { Write-Host "ComfyUI install_dir: $dir - main.py NICHT gefunden"; $problems++ }
  } else { Write-Host "ComfyUI install_dir: nicht gesetzt" }
} else { Write-Host "config\local.toml: FEHLT (Vorlage: config\local.example.toml)"; $problems++ }

Write-Host "Hinweis: ComfyUI-API-Pruefung ist noch nicht implementiert (Phase 1/2)."
if ($problems -gt 0) { Write-Host "Ergebnis: $problems Problem(e)"; exit 1 }
Write-Host "Ergebnis: OK"
exit 0
