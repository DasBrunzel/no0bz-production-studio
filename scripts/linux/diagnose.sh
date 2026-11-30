#!/usr/bin/env bash
# Diagnose (FUNKTIONIERT): liest nur, veraendert nichts.
set -u
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
echo "== no0bz Production Studio (Reference Studio) - Diagnose (Linux) =="
echo "Projekt: $ROOT"
. /etc/os-release 2>/dev/null && echo "OS: ${PRETTY_NAME:-unbekannt}"
echo "Kernel: $(uname -r)  Arch: $(uname -m)"
echo "Python3: $(python3 --version 2>&1)"
[ -x "$ROOT/.venv/bin/python" ] && echo "venv: $("$ROOT/.venv/bin/python" --version 2>&1)" || echo "venv: nicht vorhanden (scripts/linux/setup.sh)"
echo "Git: $(git --version 2>&1)   Branch: $(git -C "$ROOT" branch --show-current 2>&1)"
command -v gh >/dev/null && echo "gh: $(gh --version | head -1)" || echo "gh: nicht installiert"
command -v nvidia-smi >/dev/null && nvidia-smi --query-gpu=name,memory.total,driver_version --format=csv,noheader || echo "GPU: nvidia-smi nicht verfuegbar"
[ -f "$ROOT/config/local.toml" ] && echo "config/local.toml: vorhanden" || echo "config/local.toml: FEHLT (Vorlage: config/local.example.toml)"
echo "Hinweis: Diese Diagnose prueft ComfyUI noch nicht (noch nicht implementiert)."
