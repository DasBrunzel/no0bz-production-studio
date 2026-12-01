#!/usr/bin/env bash
# Startet die ComfyUI des Projekts (eigene venv, nur lokal erreichbar).
# Einstellungen: config/local.toml [comfyui] install_dir/host/port; Umgebungsvariablen
# COMFYUI_DIR, COMFYUI_HOST, COMFYUI_PORT haben Vorrang. Weitere Argumente gehen an ComfyUI.
# Erwartet: <install_dir>/main.py und eine venv unter <install_dir>/../venv (oder <install_dir>/venv).
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
CFG="$ROOT/config/local.toml"

cfg_get() { # Schluessel aus [comfyui] lesen (einfaches TOML)
  [ -f "$CFG" ] || return 0
  awk -v k="$1" '/^\[/{s=($0=="[comfyui]")} s && $1==k {sub(/^[^=]*=[ \t]*/,""); gsub(/^"|"[ \t]*(#.*)?$/,""); print; exit}' "$CFG"
}

DIR="${COMFYUI_DIR:-$(cfg_get install_dir)}"
HOST="${COMFYUI_HOST:-$(cfg_get host)}"; HOST="${HOST:-127.0.0.1}"
PORT="${COMFYUI_PORT:-$(cfg_get port)}"; PORT="${PORT:-8188}"
DIR="${DIR:-$HOME/no0bz-reference-studio-comfyui/ComfyUI}"

[ -f "$DIR/main.py" ] || { echo "FEHLER: $DIR/main.py nicht gefunden (install_dir pruefen)." >&2; exit 1; }
PY=""
# Bevorzugt: venv-cu130-t214 (Torch 2.14+cu130, noetig fuer 10-s-Clips und den LTX-Upscaler auf 8 GB), dann venv-cu130, dann venv.
for c in "$DIR/../venv-cu130-t214/bin/python" "$DIR/../venv/bin/python" "$DIR/venv/bin/python"; do [ -x "$c" ] && PY="$c" && break; done
[ -n "$PY" ] || { echo "FEHLER: keine venv bei $DIR gefunden." >&2; exit 1; }
if (exec 3<>"/dev/tcp/$HOST/$PORT") 2>/dev/null; then
  echo "FEHLER: $HOST:$PORT ist bereits belegt (laeuft ComfyUI schon?)." >&2; exit 1
fi

echo "ComfyUI: $DIR"
echo "URL:     http://$HOST:$PORT"
cd "$DIR"
# Auf 8 GB VRAM immer --lowvram, sofern kein anderer VRAM-Modus angegeben ist.
EXTRA=(--lowvram)
for a in "$@"; do case "$a" in --gpu-only|--highvram|--normalvram|--lowvram|--novram|--cpu) EXTRA=();; esac; done
export PYTHONWARNINGS='ignore:`torch.jit.script` is deprecated:FutureWarning'
exec "$PY" main.py --listen "$HOST" --port "$PORT" "${EXTRA[@]}" "$@"
