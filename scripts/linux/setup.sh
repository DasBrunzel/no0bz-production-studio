#!/usr/bin/env bash
# Setup (FUNKTIONIERT teilweise): legt NUR die projekteigene .venv an. Keine Abhaengigkeiten, kein Eingriff in ComfyUI/Conda.
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
PY=/usr/bin/python3; [ -x "$PY" ] || PY="$(command -v python3)"
if [ -d "$ROOT/.venv" ]; then echo ".venv existiert bereits - nichts geaendert."; else
  echo "Lege .venv an mit $PY ..."; "$PY" -m venv "$ROOT/.venv"; echo "OK: $("$ROOT/.venv/bin/python" --version)"; fi
[ -f "$ROOT/config/local.toml" ] || { cp "$ROOT/config/local.example.toml" "$ROOT/config/local.toml"; echo "config/local.toml aus Vorlage erstellt - bitte Pfade eintragen."; }
echo "Hinweis: Projekt-Abhaengigkeiten sind noch nicht definiert (spaetere Phase)."
