"""Charakter-/Referenzkarten: Infos pro Ordner (`card.json`) und pro Bild (`<bild>.info.json`).

Bilder und Sidecar-JSON der Engine werden nur gelesen. Automatische Erstellungsinfos stammen aus dem
Sidecar (falls vorhanden), eigene Eintraege der Karte ueberschreiben sie in der Anzeige.
"""
import json
import os
from datetime import datetime
from pathlib import Path

from .errors import StudioError
from .review import IMAGE_SUFFIXES

CATEGORIES = ["Charakter", "Ort", "Requisit", "Sonstiges"]
CARD_FIELDS = ["display_name", "category", "role", "age", "description", "appearance", "outfit",
               "traits", "tags", "notes", "main_image"]
INFO_FIELDS = ["model", "lora", "duration_s", "seed", "prompt", "source", "created", "notes"]
MAX_TEXT = 5000


def _read(f: Path) -> dict:
    try:
        return json.loads(f.read_text("utf-8")) if f.is_file() else {}
    except ValueError:
        return {}


def _write(f: Path, data: dict) -> None:
    data = dict(data, updated_at=datetime.now().isoformat(timespec="seconds"))
    tmp = f.with_name(f.name + ".tmp")
    tmp.write_text(json.dumps(data, indent=1, ensure_ascii=False), "utf-8")
    os.replace(tmp, f)


def _clean(fields: dict, allowed: list[str]) -> dict:
    out = {}
    for k in allowed:
        if k in fields and fields[k] is not None:
            out[k] = str(fields[k])[:MAX_TEXT]
    return out


def _images(folder: Path) -> list[Path]:
    return sorted(p for p in folder.iterdir() if p.is_file() and p.suffix.lower() in IMAGE_SUFFIXES)


def auto_info(img: Path) -> dict:
    """Erstellungsinfos aus dem Engine-Sidecar `<bild>.json` (nur lesen)."""
    meta = _read(img.with_suffix(".json"))
    if not meta or "workflow" not in meta:
        return {}
    wf = meta.get("workflow") or {}
    models = meta.get("models") or []
    loras = [m for m in models if "lora" in m.lower() or "lightning" in m.lower() or "realskin" in m.lower()
             or "highdetail" in m.lower()]
    out = {"model": f"{meta.get('engine', '')} / {wf.get('id', '')}".strip(" /"),
           "lora": ", ".join(loras), "seed": meta.get("seed"), "prompt": meta.get("prompt"),
           "created": meta.get("saved_at"), "source": "Studio",
           "format": meta.get("format"), "all_models": models}
    if meta.get("duration_s") is not None:
        out["duration_s"] = meta["duration_s"]
    return {k: v for k, v in out.items() if v not in (None, "", [])}


class CardStore:
    def __init__(self, roots: list[Path], skip_names=()):
        self.roots = [Path(r).resolve() for r in roots]
        self.skip = set(skip_names)

    # --- Aufloesung (nur direkte Unterordner der Referenzordner) ---
    def folder(self, key: str) -> Path:
        try:
            idx, name = key.split("/", 1)
            root = self.roots[int(idx)]
        except (ValueError, IndexError):
            raise StudioError("Unbekannte Karte.")
        p = (root / name).resolve()
        if "/" in name or "\\" in name or p.parent != root or not p.is_dir():
            raise StudioError("Unbekannte Karte.")
        return p

    def image(self, key: str, filename: str) -> Path:
        f = self.folder(key)
        p = (f / filename).resolve()
        if p.parent != f or p.suffix.lower() not in IMAGE_SUFFIXES or not p.is_file():
            raise StudioError("Unbekanntes Bild.")
        return p

    @staticmethod
    def _default_category(root: Path) -> str:
        n = root.name.lower()
        return "Ort" if n.startswith("ort") else "Requisit" if n.startswith("requ") else "Charakter"

    @staticmethod
    def _main(card: dict, imgs: list[Path]) -> str:
        names = [p.name for p in imgs]
        if card.get("main_image") in names:
            return card["main_image"]
        for p in imgs:
            if "portrait" in p.name.lower() and "ohne" not in p.name.lower():
                return p.name
        return names[0] if names else ""

    # --- Lesen ---
    def list(self) -> list[dict]:
        out = []
        for i, root in enumerate(self.roots):
            if not root.is_dir():
                continue
            for d in sorted(p for p in root.iterdir() if p.is_dir() and p.name not in self.skip):
                imgs = _images(d)
                if not imgs:
                    continue
                card = _read(d / "card.json")
                out.append({"key": f"{i}/{d.name}", "folder": d.name, "root": root.name,
                            "title": card.get("display_name") or d.name.replace("-", " "),
                            "category": card.get("category") or self._default_category(root),
                            "role": card.get("role", ""), "tags": card.get("tags", ""),
                            "n_images": len(imgs), "main_image": self._main(card, imgs),
                            "has_card": bool(card)})
        return out

    def get(self, key: str) -> dict:
        d = self.folder(key)
        card = _read(d / "card.json")
        imgs = _images(d)
        images = []
        for p in imgs:
            manual = _read(p.with_suffix(".info.json"))
            auto = auto_info(p)
            merged = {**auto, **{k: v for k, v in manual.items() if k in INFO_FIELDS and v != ""}}
            if "created" not in merged:
                merged["created"] = datetime.fromtimestamp(p.stat().st_mtime).isoformat(timespec="seconds")
            if "source" not in merged:
                merged["source"] = "Upload / unbekannt"
            images.append({"name": p.name, "info": merged, "manual": {k: manual[k] for k in INFO_FIELDS if k in manual},
                           "auto": auto})
        fields = {k: card.get(k, "") for k in CARD_FIELDS}
        fields["display_name"] = fields["display_name"] or d.name.replace("-", " ")
        fields["category"] = fields["category"] or self._default_category(d.parent)
        fields["main_image"] = self._main(card, imgs)
        return {"key": key, "folder": d.name, "fields": fields, "images": images, "categories": CATEGORIES}

    # --- Schreiben (nur card.json / .info.json) ---
    def set_card(self, key: str, fields: dict) -> dict:
        d = self.folder(key)
        clean = _clean(fields, CARD_FIELDS)
        if clean.get("category") and clean["category"] not in CATEGORIES:
            raise StudioError(f"Kategorie muss eine von {', '.join(CATEGORIES)} sein.")
        if clean.get("main_image") and clean["main_image"] not in [p.name for p in _images(d)]:
            raise StudioError("Hauptbild nicht im Ordner.")
        card = {**_read(d / "card.json"), **clean}
        _write(d / "card.json", card)
        return self.get(key)

    def set_info(self, key: str, filename: str, fields: dict) -> dict:
        p = self.image(key, filename)
        info = {**_read(p.with_suffix(".info.json")), **_clean(fields, INFO_FIELDS)}
        _write(p.with_suffix(".info.json"), info)
        return self.get(key)
