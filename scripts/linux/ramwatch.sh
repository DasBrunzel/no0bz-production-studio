#!/usr/bin/env bash
# Schutz fuer schwere ComfyUI-Laeufe (Video): bricht den laufenden Auftrag ab (POST /interrupt), wenn der freie Arbeitsspeicher
# unter RAMWATCH_MIN_MB (Standard 2500) faellt; sonst haengt der Rechner. Aufruf: scripts/linux/ramwatch.sh [Port, Standard 8188]
PORT="${1:-${COMFYUI_PORT:-8188}}"; MIN="${RAMWATCH_MIN_MB:-2500}"
while true; do
  av=$(awk '/MemAvailable/ {print int($2/1024)}' /proc/meminfo)
  if [ "$av" -lt "$MIN" ]; then
    curl -s -X POST "http://127.0.0.1:$PORT/interrupt" >/dev/null
    echo "$(date +%T) RAM-Schutz: Auftrag abgebrochen (frei $av MB)" >&2
    sleep 20
  fi
  sleep 3
done
