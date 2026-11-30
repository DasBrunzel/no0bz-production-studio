#!/usr/bin/env bash
# Baut die Oberflaeche aus src/no0bz_production_studio/ui/frontend nach src/no0bz_production_studio/ui/static (wird mitversioniert).
# Nur fuer Aenderungen an der Oberflaeche noetig; der Betrieb (start.sh) braucht kein Node.
# Installiert die in package-lock.json festgelegten Pakete nur nach frontend/node_modules (Internet noetig).
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
command -v npm >/dev/null || { echo "npm nicht gefunden (Node.js wird nur zum Bauen gebraucht)." >&2; exit 1; }
cd "$ROOT/src/no0bz_production_studio/ui/frontend"
npm ci --ignore-scripts
npm run build
echo "Fertig. Seite im Browser neu laden und src/no0bz_production_studio/ui/static mit einchecken."
