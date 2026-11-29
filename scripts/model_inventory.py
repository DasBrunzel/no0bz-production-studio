#!/usr/bin/env python3
"""Erstellt ein Markdown-Inventar eines ComfyUI-models-Ordners (nur lesend).
Aufruf: model_inventory.py MODELS_DIR [AUSGABE.md]   (plattformneutral, nur Standardbibliothek)"""
import sys
from datetime import date
from pathlib import Path

EXT = {".safetensors", ".gguf", ".pth", ".pt", ".ckpt", ".bin", ".onnx"}

def gib(n): return f"{n / 1024**3:.2f}"

def main():
    root = Path(sys.argv[1]).expanduser()
    lines = [f"# Modellinventar (automatisch erzeugt {date.today()})", "",
             "Nur lesend erfasst. Pfade relativ zum models-Ordner; Größe in GiB.", ""]
    total = 0
    for sub in sorted(p for p in root.iterdir() if p.is_dir()):
        files = sorted(f for f in sub.rglob("*") if f.is_file() and f.suffix.lower() in EXT)
        if not files:
            continue
        size = sum(f.stat().st_size for f in files); total += size
        lines += [f"## {sub.name} ({len(files)} Dateien, {gib(size)} GiB)", "", "| Datei | GiB |", "|---|---|"]
        lines += [f"| `{f.relative_to(sub).as_posix()}` | {gib(f.stat().st_size)} |" for f in files]
        lines.append("")
    lines.insert(4, f"**Gesamt: {gib(total)} GiB**\n")
    out = "\n".join(lines) + "\n"
    if len(sys.argv) > 2:
        Path(sys.argv[2]).write_text(out, encoding="utf-8")
    else:
        print(out)

if __name__ == "__main__":
    main()
