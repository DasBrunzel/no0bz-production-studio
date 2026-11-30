#!/usr/bin/env bash
# Startet die lokale Studio-Oberflaeche (nur 127.0.0.1). ComfyUI wird NICHT gestartet (scripts/linux/start_comfyui.sh).
# Optional: STUDIO_DATA_DIR=<Ordner> setzt den Ergebnisordner.
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
PY="$ROOT/.venv/bin/python"
[ -x "$PY" ] || { echo "Keine .venv: zuerst scripts/linux/setup.sh ausfuehren." >&2; exit 1; }
"$PY" -c "import fastapi, uvicorn, PIL" 2>/dev/null || { echo "Fehlende Pakete: $PY -m pip install -r requirements-ui.txt" >&2; exit 1; }
PORT="$("$PY" -c "import sys; sys.path.insert(0, '$ROOT/src'); from no0bz_production_studio.config import load_settings; print(load_settings().ui_port)")"
echo "Studio-Oberflaeche: http://127.0.0.1:$PORT  (Beenden mit Strg+C)"
cd "$ROOT" && PYTHONPATH="$ROOT/src" exec "$PY" -m no0bz_production_studio.ui.app
