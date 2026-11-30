#!/usr/bin/env bash
# Setup (FUNKTIONIERT teilweise): legt NUR die projekteigene .venv an. Keine Abhaengigkeiten, kein Eingriff in ComfyUI/Conda.
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
# Bevorzugt 3.11-3.13 (Wheels fuer onnxruntime/insightface); Ueberschreiben mit STUDIO_PYTHON.
PY="${STUDIO_PYTHON:-}"
for c in /usr/bin/python3.11 /usr/bin/python3.12 /usr/bin/python3.13 /usr/bin/python3; do [ -n "$PY" ] && break; [ -x "$c" ] && PY="$c"; done
[ -n "$PY" ] || PY="$(command -v python3)"
if [ -d "$ROOT/.venv" ]; then echo ".venv existiert bereits - nichts geaendert."; else
  echo "Lege .venv an mit $PY ..."; "$PY" -m venv "$ROOT/.venv"; echo "OK: $("$ROOT/.venv/bin/python" --version)"; fi
[ -f "$ROOT/config/local.toml" ] || { cp "$ROOT/config/local.example.toml" "$ROOT/config/local.toml"; echo "config/local.toml aus Vorlage erstellt - bitte Pfade eintragen."; }
echo "Hinweis: Der Kern (src/no0bz_production_studio) braucht keine Pakete. Optional fuer die Gesichtsmetrik: .venv/bin/pip install -r requirements-qc.txt"
