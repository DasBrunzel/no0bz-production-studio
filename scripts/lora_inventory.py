"""Erfasst LoRAs (nur lesend): Name, Groesse, Basismodell, Rang, Nutzung in workflows/manifest.json.

Liest nur den Safetensors-Header (JSON am Dateianfang), keine Gewichte. Ordner: --dir (mehrfach) oder
<comfyui.install_dir>/models/loras aus config/local.toml. Ausgabe: Markdown-Tabelle auf stdout.
"""
from __future__ import annotations

import argparse
import json
import re
import struct
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def header(path: Path) -> dict:
    with path.open("rb") as fh:
        n = struct.unpack("<Q", fh.read(8))[0]
        return json.loads(fh.read(n))


def guess_base(name: str, keys: list[str], meta: dict) -> str:
    base = meta.get("ss_base_model_version") or meta.get("base_model") or meta.get("modelspec.architecture")
    if base:
        return str(base)[:60]
    first = keys[0] if keys else ""
    if "single_transformer_blocks" in first or "double_blocks" in first:
        return "Flux-Familie (aus Tensornamen)"
    if "transformer_blocks" in first and "add_k_proj" in first:
        return "Qwen Image Edit (aus Tensornamen)"
    if "transformer_blocks" in first:
        return "Qwen/Krea (aus Tensornamen)"
    return "unbekannt"


def rank(h: dict) -> str:
    for k, v in h.items():
        if k != "__metadata__" and ("lora_A" in k or "lora_down" in k):
            return str(min(v["shape"]))
    return "?"


def usage() -> dict[str, list[str]]:
    out: dict[str, list[str]] = {}
    manifest = json.loads((ROOT / "workflows" / "manifest.json").read_text(encoding="utf-8"))
    for w in manifest["workflows"]:
        text = (ROOT / "workflows" / w["file"]).read_text(encoding="utf-8")
        for ln in set(re.findall(r'"lora_name"\s*:\s*"([^"{}]+)"', text)):
            out.setdefault(Path(ln).name, []).append(w["id"])
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", action="append", type=Path)
    a = ap.parse_args()
    dirs = a.dir
    if not dirs:
        cfg = tomllib.loads((ROOT / "config" / "local.toml").read_text(encoding="utf-8"))
        dirs = [Path(cfg["comfyui"]["install_dir"]) / "models" / "loras"]
    use = usage()
    print("| Datei | MB | Basis (Metadaten/Tensornamen) | Rang | Workflows |\n|---|---|---|---|---|")
    for d in dirs:
        for f in sorted(d.rglob("*.safetensors")):
            h = header(f)
            keys = [k for k in h if k != "__metadata__"]
            wf = use.get(f.name, [])
            wfs = ", ".join(wf[:3]) + (f" (+{len(wf) - 3})" if len(wf) > 3 else "")
            print(f"| {f.relative_to(d).as_posix()} | {f.stat().st_size / 1e6:.0f} | "
                  f"{guess_base(f.name, keys, h.get('__metadata__', {}))} | {rank(h)} | {wfs or '-'} |")


if __name__ == "__main__":
    main()
