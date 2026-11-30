# Baut die Oberflaeche aus src\no0bz_production_studio\ui\frontend nach src\no0bz_production_studio\ui\static (wird mitversioniert).
# Nur fuer Aenderungen an der Oberflaeche noetig; der Betrieb (start.ps1) braucht kein Node.
# Installiert die in package-lock.json festgelegten Pakete nur nach frontend\node_modules (Internet noetig).
$ErrorActionPreference = "Stop"
$root = Resolve-Path (Join-Path $PSScriptRoot "..\..")
if (-not (Get-Command npm.cmd -ErrorAction SilentlyContinue)) {
    Write-Host "npm nicht gefunden (Node.js wird nur zum Bauen gebraucht)." -ForegroundColor Red; exit 1
}
Push-Location (Join-Path $root "src\no0bz_production_studio\ui\frontend")
try {
    & npm.cmd ci --ignore-scripts
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
    & npm.cmd run build
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
} finally { Pop-Location }
Write-Host "Fertig. Seite im Browser neu laden und src\no0bz_production_studio\ui\static mit einchecken."
