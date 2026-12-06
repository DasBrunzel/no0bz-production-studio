"""LoRA-Katalog pruefen und Hashes ergaenzen (nur lesend, ausser `hash --write` auf workflows/lora_catalog.json).

  python3 scripts/lora_catalog_tool.py check [--hash]   Katalog gegen den LoRA-Ordner (fehlend, unbekannt, Basis, Hash)
  python3 scripts/lora_catalog_tool.py hash [--write]   SHA-256 fuer Eintraege ohne Hash berechnen (einmalig; grosse Dateien)
Ordner: --dir oder <comfyui.install_dir>/models/loras aus config/local.toml.
"""
from __future__ import annotations

import argparse
import json
import sys
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from no0bz_production_studio import loras  # noqa: E402
from no0bz_production_studio.results import sha256_file  # noqa: E402


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["check", "hash"])
    ap.add_argument("--dir", type=Path)
    ap.add_argument("--hash", action="store_true", help="check: Hashes nachrechnen")
    ap.add_argument("--write", action="store_true", help="hash: in den Katalog schreiben")
    a = ap.parse_args()
    d = a.dir or Path(tomllib.loads((ROOT / "config" / "local.toml").read_text(encoding="utf-8"))["comfyui"]["install_dir"]) / "models" / "loras"
    cat = loras.LoraCatalog.load(ROOT / "workflows")
    if a.cmd == "check":
        res = loras.problems(cat, d, check_hash=a.hash)
        for k, v in res.items():
            print(f"{k}: {len(v)}")
            for x in v:
                print("  ", x)
        return 1 if any(res[k] for k in ("missing", "base_mismatch", "hash_mismatch")) else 0
    path = ROOT / "workflows" / "lora_catalog.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    for e in data["loras"]:
        f = d / e["file"]
        if not e.get("sha256") and f.is_file():
            e["sha256"] = sha256_file(f)
            print("Hash:", e["file"], e["sha256"][:12])
    if a.write:
        path.write_text(json.dumps(data, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
