"""config/local.toml aus der Oberflaeche lesen und aendern (mit Sicherung, ohne Kommentare zu behalten)."""
import os
import shutil
import tomllib
from pathlib import Path

from .config import ROOT
from .errors import StudioError

FILE = ROOT / "config" / "local.toml"


def _q(s: str) -> str:
    return '"' + str(s).replace("\\", "/").replace('"', "") + '"'


def dumps(data: dict) -> str:
    lines = ["# Lokale Einstellungen (von der Oberflaeche geschrieben; Sicherung: local.toml.bak). Nicht versioniert.", ""]
    scalars = {k: v for k, v in data.items() if not isinstance(v, dict)}
    for k, v in scalars.items():
        lines.append(f"{k} = {_val(v)}")
    for table, body in ((k, v) for k, v in data.items() if isinstance(v, dict)):
        lines += ["", f"[{table}]"]
        for k, v in body.items():
            if isinstance(v, list):
                lines.append(f"{k} = [")
                lines += [f"    {_val(x)}," for x in v]
                lines.append("]")
            else:
                lines.append(f"{k} = {_val(v)}")
    return "\n".join(lines) + "\n"


def _val(v) -> str:
    if isinstance(v, bool):
        return "true" if v else "false"
    if isinstance(v, (int, float)):
        return str(v)
    return _q(v)


def read(file: Path = FILE) -> dict:
    return tomllib.loads(Path(file).read_text("utf-8")) if Path(file).is_file() else {}


def current(file: Path = FILE) -> dict:
    d = read(file)
    c, p, u = d.get("comfyui", {}), d.get("paths", {}), d.get("ui", {})
    return {"comfy_dir": c.get("install_dir", ""), "comfy_host": c.get("host", "127.0.0.1"), "comfy_port": c.get("port", 8188),
            "data_dir": p.get("data_dir", ""), "reference_dirs": list(p.get("reference_dirs", [])),
            "nas_assets_dir": p.get("nas_assets_dir", ""), "ui_port": u.get("port", 8765)}


def update(changes: dict, file: Path = FILE, create_dirs: bool = False) -> dict:
    file = Path(file)
    d = read(file)
    c, p, u = d.setdefault("comfyui", {}), d.setdefault("paths", {}), d.setdefault("ui", {})

    def folder(path, must_exist=True, what="Ordner"):
        path = str(path).strip()
        if not path:
            return ""
        pp = Path(path).expanduser()
        if not pp.is_absolute():
            raise StudioError(f"{what}: bitte einen absoluten Pfad angeben ({path}).")
        if not pp.is_dir():
            if create_dirs and not must_exist:
                pp.mkdir(parents=True, exist_ok=True)
            elif must_exist or not create_dirs:
                raise StudioError(f"{what} existiert nicht: {pp}")
        return str(pp)
    if "comfy_dir" in changes:
        v = folder(changes["comfy_dir"], what="ComfyUI-Ordner")
        if v and not (Path(v) / "main.py").is_file():
            raise StudioError(f"In {v} liegt keine main.py (ComfyUI-Ordner?).")
        c["install_dir"] = v
    if "comfy_host" in changes:
        h = str(changes["comfy_host"]).strip()
        if h not in ("127.0.0.1", "localhost"):
            raise StudioError("ComfyUI-Host: nur 127.0.0.1 oder localhost.")
        c["host"] = h
    for key, tgt, name in (("comfy_port", (c, "port"), "ComfyUI-Port"), ("ui_port", (u, "port"), "Port der Oberflaeche")):
        if key in changes:
            try:
                v = int(changes[key])
            except (TypeError, ValueError):
                raise StudioError(f"{name} muss eine Zahl sein.")
            if not 1024 <= v <= 65535:
                raise StudioError(f"{name}: 1024 bis 65535.")
            tgt[0][tgt[1]] = v
    if "data_dir" in changes:
        p["data_dir"] = folder(changes["data_dir"], must_exist=False, what="Ergebnisordner")
    if "reference_dirs" in changes:
        dirs = changes["reference_dirs"]
        if not isinstance(dirs, list) or len(dirs) > 20:
            raise StudioError("reference_dirs: Liste mit hoechstens 20 Ordnern.")
        p["reference_dirs"] = [folder(x, must_exist=False, what="Referenzordner") for x in dirs if str(x).strip()]
    if "nas_assets_dir" in changes:
        p["nas_assets_dir"] = str(changes["nas_assets_dir"]).strip()
    text = dumps(d)
    tomllib.loads(text)  # Selbsttest: geschriebene Datei muss lesbar sein
    file.parent.mkdir(parents=True, exist_ok=True)
    if file.is_file():
        from datetime import datetime
        shutil.copy2(file, file.with_name(file.name + ".bak"))  # letzte Sicherung
        shutil.copy2(file, file.with_name(f"{file.name}.bak-{datetime.now():%Y%m%d-%H%M%S}"))
        olds = sorted(file.parent.glob(file.name + ".bak-*"))
        for o in olds[:-10]:
            o.unlink(missing_ok=True)
    tmp = file.with_name(file.name + ".tmp")
    tmp.write_text(text, "utf-8")
    os.replace(tmp, file)
    return current(file)
