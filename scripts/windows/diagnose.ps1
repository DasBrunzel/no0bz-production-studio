# Diagnose (FUNKTIONIERT): liest nur, veraendert nichts.
$Root = (Resolve-Path (Join-Path $PSScriptRoot "..\..")).Path
Write-Host "== NO0BZ Reference Studio - Diagnose (Windows) =="
Write-Host "Projekt: $Root"
$os = Get-CimInstance Win32_OperatingSystem
Write-Host "OS: $($os.Caption) $($os.Version)  Arch: $($os.OSArchitecture)"
$py = Get-Command py -ErrorAction SilentlyContinue
if ($py) { Write-Host "Python: $(py -3 --version 2>&1)" } else { Write-Host "Python: 'py' nicht gefunden" }
$venv = Join-Path $Root ".venv\Scripts\python.exe"
if (Test-Path $venv) { Write-Host "venv: $(& $venv --version 2>&1)" } else { Write-Host "venv: nicht vorhanden (scripts\windows\setup.ps1)" }
if (Get-Command git -ErrorAction SilentlyContinue) { Write-Host "Git: $(git --version)  Branch: $(git -C $Root branch --show-current)" } else { Write-Host "Git: nicht installiert" }
if (Get-Command gh -ErrorAction SilentlyContinue) { Write-Host "gh: $((gh --version)[0])" } else { Write-Host "gh: nicht installiert" }
if (Get-Command nvidia-smi -ErrorAction SilentlyContinue) { nvidia-smi --query-gpu=name,memory.total,driver_version --format=csv,noheader } else { Write-Host "GPU: nvidia-smi nicht verfuegbar" }
if (Test-Path (Join-Path $Root "config\local.toml")) { Write-Host "config\local.toml: vorhanden" } else { Write-Host "config\local.toml: FEHLT (Vorlage: config\local.example.toml)" }
Write-Host "Hinweis: Diese Diagnose prueft ComfyUI noch nicht (noch nicht implementiert)."
