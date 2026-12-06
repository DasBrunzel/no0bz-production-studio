"""Charakter-/Referenzkarten: Infos pro Ordner (`card.json`) und pro Bild (`<bild>.info.json`).

Bilder und Sidecar-JSON der Engine werden nur gelesen. Automatische Erstellungsinfos stammen aus dem
Sidecar (falls vorhanden), eigene Eintraege der Karte ueberschreiben sie in der Anzeige.
"""
import json
import os
import re
import shutil
from datetime import datetime
from pathlib import Path

from .content_policy import MINOR, age_mode
from .errors import StudioError
from .review import IMAGE_SUFFIXES

CATEGORIES = ["Charakter", "Ort", "Requisit", "Sonstiges"]
CARD_FIELDS = ["display_name", "group", "origin", "role", "age", "description", "appearance", "outfit",
               "traits", "tags", "notes", "main_image"]
INFO_FIELDS = ["title", "group", "origin", "model", "lora", "duration_s", "seed", "prompt", "source", "created", "notes"]
MAX_TEXT = 5000
ORIGINS = ("fictional", "real_photo")   # erfundene Figur | Foto einer realen Person
DEFAULT_ORIGIN = "real_photo"            # ohne Angabe vorsichtshalber wie ein Foto einer realen Person behandelt


def apply_age_rules(clean: dict, current: dict | None = None) -> dict:
    """Alter bestimmt den Modus. Unter 18 (Kinder-/Jugend-Modus): Foto einer realen Person ist verboten; die Herkunft 'erfundene Figur'
    muss ausdruecklich gesetzt sein (kein Automatismus), sonst bleibt der Auftrag mit dieser Karte gesperrt."""
    age = clean["age"] if "age" in clean else (current or {}).get("age")
    if age_mode(age) == MINOR:
        origin = clean.get("origin", (current or {}).get("origin"))
        if origin == "real_photo":
            raise StudioError("Kinder-/Jugend-Charaktere nur als erfundene Figur: keine Fotos realer Kinder.")
    return clean


def check_origin(value) -> None:
    if value not in ("", None) and value not in ORIGINS:
        raise StudioError("Herkunft: 'fictional' (erfundene Figur) oder 'real_photo' (Foto einer realen Person).")
TRASH = "_papierkorb"


def safe_folder(name: str) -> str:
    """'Jessy Fraser' -> 'Jessy-Fraser'; nur Buchstaben, Ziffern, Bindestrich, Unterstrich."""
    n = re.sub(r"[^\w\-]", "", "-".join(str(name).split()), flags=re.UNICODE).strip("-._")
    if not n or n.startswith("_"):
        raise StudioError("Ungueltiger Ordnername.")
    return n


def safe_stem(name: str) -> str:
    n = re.sub(r"[^\w\-]", "_", Path(str(name)).stem, flags=re.UNICODE).strip("_")
    if not n:
        raise StudioError("Ungueltiger Dateiname.")
    return n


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


def _lora_label(r: dict) -> str:
    s = r.get("strength")
    return f"{r['file']} ({s:g})" if isinstance(s, (int, float)) else str(r["file"])


def auto_info(img: Path) -> dict:
    """Erstellungsinfos aus dem Engine-Sidecar `<bild>.json` (nur lesen)."""
    meta = _read(img.with_suffix(".json"))
    if not meta or "workflow" not in meta:
        return {}
    wf = meta.get("workflow") or {}
    models = meta.get("models") or []
    rows = [r for r in (meta.get("loras") or []) if isinstance(r, dict) and r.get("file")]
    if "loras" in meta:  # Protokoll mit LoRA-Liste (ab 2026-12-06): Namensraterei entfaellt
        lora_text = ", ".join(_lora_label(r) for r in rows)
    else:  # aeltere Protokolle: LoRAs grob am Modellnamen erkennen
        lora_text = ", ".join(m for m in models if "lora" in m.lower() or "lightning" in m.lower() or "realskin" in m.lower()
                              or "highdetail" in m.lower())
    out = {"model": f"{meta.get('engine', '')} / {wf.get('id', '')}".strip(" /"),
           "lora": lora_text, "loras": rows, "seed": meta.get("seed"), "prompt": meta.get("prompt"),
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

    def key_of(self, path: Path) -> str | None:
        """Kartenschluessel (`Wurzel/Ordner`) zu einer Bilddatei in einem Kartenordner, sonst None."""
        p = Path(path).resolve()
        for i, root in enumerate(self.roots):
            try:
                parts = p.relative_to(root).parts
            except ValueError:
                continue
            if len(parts) >= 2:
                return f"{i}/{parts[0]}"
        return None

    def image(self, key: str, filename: str) -> Path:
        f = self.folder(key)
        p = (f / filename).resolve()
        if p.parent != f or p.suffix.lower() not in IMAGE_SUFFIXES or not p.is_file():
            raise StudioError("Unbekanntes Bild.")
        return p

    @staticmethod
    def _cat_of(root: Path) -> str:
        n = root.name.lower()
        return "Ort" if n.startswith("ort") else "Requisit" if n.startswith("requ") else "Charakter"

    def root_category(self, i: int) -> str:
        """Die Kategorie ergibt sich aus dem Referenzordner (orte -> Ort, requ... -> Requisit, sonst Charakter)."""
        return self._cat_of(self.roots[i])

    def category_root(self, category: str) -> int:
        for i, r in enumerate(self.roots):
            if self._cat_of(r) == category:
                return i
        raise StudioError(f"Kein Referenzordner fuer die Kategorie {category} konfiguriert.")

    def available_categories(self) -> list[str]:
        return [c for c in CATEGORIES if any(self._cat_of(r) == c for r in self.roots)]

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
            for d in sorted(p for p in root.iterdir() if p.is_dir() and not p.name.startswith("_")):
                imgs = _images(d)
                if not imgs and not (d / "card.json").is_file():
                    continue  # leere Ordner ohne Karte nicht anzeigen
                card = _read(d / "card.json")
                cat = self.root_category(i)
                main = self._main(card, imgs)
                by_cat = {cat: {"main_image": main, "n": len(imgs)}}
                fg = card.get("group", "")
                infos = {im.name: _read(im.with_suffix(".info.json")) for im in imgs}
                groups = sorted({infos[im.name].get("group") or fg for im in imgs} - {""})
                if d.name in self.skip and not groups:
                    continue  # Modellordner nur zeigen, wenn Bilder darin einer Gruppe zugeordnet sind
                group_images: dict = {}
                for im in imgs:
                    g_ = infos[im.name].get("group") or fg
                    if g_:
                        group_images.setdefault(g_, []).append({"name": im.name, "title": infos[im.name].get("title") or im.stem})
                out.append({"is_model_folder": d.name in self.skip, "by_category": by_cat, "groups": groups, "group_images": group_images, "group": fg, "key": f"{i}/{d.name}", "folder": d.name, "root": root.name,
                            "title": card.get("display_name") or d.name.replace("-", " "),
                            "category": cat,
                            "role": card.get("role", ""), "tags": card.get("tags", ""),
                            "origin": card.get("origin") if card.get("origin") in ORIGINS else DEFAULT_ORIGIN,
                            "age_mode": age_mode(card.get("age")),
                            "n_images": len(imgs), "main_image": self._main(card, imgs),
                            "has_card": bool(card)})
        return out

    def get(self, key: str) -> dict:
        d = self.folder(key)
        card = _read(d / "card.json")
        imgs = _images(d)
        fields_cat = self.root_category(int(key.split("/", 1)[0]))
        images = []
        for p in imgs:
            manual = _read(p.with_suffix(".info.json"))
            auto = auto_info(p)
            merged = {**auto, **{k: v for k, v in manual.items() if k in INFO_FIELDS and v != ""}}
            if "created" not in merged:
                merged["created"] = datetime.fromtimestamp(p.stat().st_mtime).isoformat(timespec="seconds")
            if "source" not in merged:
                merged["source"] = "Upload / unbekannt"
            merged["group"] = manual.get("group") or card.get("group", "")
            images.append({"name": p.name, "info": merged, "manual": {k: manual[k] for k in INFO_FIELDS if k in manual},
                           "auto": auto})
        fields = {k: card.get(k, "") for k in CARD_FIELDS}
        fields["display_name"] = fields["display_name"] or d.name.replace("-", " ")
        fields["category"] = fields_cat
        fields["main_image"] = self._main(card, imgs)
        fields["origin_effective"] = fields["origin"] if fields["origin"] in ORIGINS else DEFAULT_ORIGIN
        fields["age_mode"] = age_mode(fields.get("age"))
        return {"key": key, "folder": d.name, "fields": fields, "images": images, "categories": self.available_categories()}

    # --- Schreiben (nur card.json / .info.json) ---
    def set_card(self, key: str, fields: dict) -> dict:
        d = self.folder(key)
        clean = _clean(fields, CARD_FIELDS)
        check_origin(clean.get("origin"))
        clean = apply_age_rules(clean, _read(d / "card.json"))
        if clean.get("main_image") and clean["main_image"] not in [p.name for p in _images(d)]:
            raise StudioError("Hauptbild nicht im Ordner.")
        card = {**_read(d / "card.json"), **clean}
        _write(d / "card.json", card)
        return self.get(key)

    def set_card_new(self, key: str, fields: dict) -> dict:
        """Karte fuer einen bestehenden Ordner ohne card.json anlegen (Name aus dem Ordnernamen)."""
        d = self.folder(key)
        clean = _clean(fields, CARD_FIELDS)
        check_origin(clean.get("origin"))
        clean = apply_age_rules(clean)
        clean.setdefault("display_name", d.name.replace("-", " "))
        _write(d / "card.json", clean)
        return self.get(key)

    def set_info(self, key: str, filename: str, fields: dict) -> dict:
        p = self.image(key, filename)
        clean = _clean(fields, INFO_FIELDS)
        check_origin(clean.get("origin"))
        info = {**_read(p.with_suffix(".info.json")), **clean}
        _write(p.with_suffix(".info.json"), info)
        return self.get(key)

    # --- Verwalten: umbenennen, verschieben, Papierkorb (nie hart loeschen, nie ueberschreiben) ---
    COMPANIONS = (".json", ".info.json", ".review.json")

    def _companions(self, p: Path):
        return [p.with_name(p.stem + c) for c in self.COMPANIONS if p.with_name(p.stem + c).is_file()]

    def _move(self, p: Path, dest_dir: Path, new_stem: str) -> Path:
        dest = dest_dir / (new_stem + p.suffix.lower())
        if dest.exists():
            raise StudioError(f"{dest.name} existiert bereits in {dest_dir.name}.")
        dest_dir.mkdir(parents=True, exist_ok=True)
        comps = self._companions(p)
        for c in comps:  # vorab pruefen, damit nichts halb verschoben wird
            if (dest_dir / (new_stem + c.name[len(p.stem):])).exists():
                raise StudioError("Zieldatei der Begleitinfos existiert bereits.")
        os.rename(p, dest)
        for c in comps:
            os.rename(c, dest_dir / (new_stem + c.name[len(p.stem):]))
        return dest

    def rename_image(self, key: str, filename: str, new_name: str) -> dict:
        p = self.image(key, filename)
        was_main = _read(p.parent / "card.json").get("main_image") == p.name
        dest = self._move(p, p.parent, safe_stem(new_name))
        if was_main:
            card = _read(p.parent / "card.json")
            card["main_image"] = dest.name
            _write(p.parent / "card.json", card)
        return self.get(key)

    def move_image(self, key: str, filename: str, target_folder: str, root_idx: int | None = None) -> dict:
        p = self.image(key, filename)
        ri = int(key.split("/", 1)[0]) if root_idx is None else root_idx
        target = self.roots[ri] / safe_folder(target_folder)
        if target.resolve() == p.parent:
            raise StudioError("Das Bild liegt schon in diesem Ordner.")
        was_main = _read(p.parent / "card.json").get("main_image") == p.name
        dest = self._move(p, target, p.stem)
        if was_main:
            card = _read(p.parent / "card.json")
            card.pop("main_image", None)
            _write(p.parent / "card.json", card)
        return {"moved_to": f"{ri}/{target.name}", "file": dest.name}

    def set_image_category(self, key: str, filename: str, category: str) -> dict:
        """Legt das Bild (mit Begleitdateien) in den Referenzordner der Kategorie, gleicher Ordnername."""
        ri = self.category_root(category)
        if ri == int(key.split("/", 1)[0]):
            raise StudioError(f"Das Bild gehoert schon zur Kategorie {category}.")
        p = self.image(key, filename)
        g = self.group_of(p)
        if g:  # Gruppe vom Ordner wuerde beim Verschieben verloren gehen: am Bild festhalten
            self.set_group(p, g)
        return self.move_image(key, filename, self.folder(key).name, root_idx=ri)

    def set_folder_category(self, key: str, category: str) -> dict:
        """Verschiebt den ganzen Ordner (Bilder, Begleitdateien, Karte) in den Referenzordner der Kategorie."""
        d = self.folder(key)
        ri = self.category_root(category)
        if ri == int(key.split("/", 1)[0]):
            raise StudioError(f"Der Ordner gehoert schon zur Kategorie {category}.")
        dest = self.roots[ri] / d.name
        if dest.exists():
            raise StudioError(f"{d.name} existiert schon in {self.roots[ri].name}. Bilder einzeln verschieben oder Ordner umbenennen.")
        shutil.move(str(d), str(dest))
        return {"key": f"{ri}/{d.name}"}

    def trash_image(self, key: str, filename: str) -> dict:
        p = self.image(key, filename)
        root = self.roots[int(key.split("/", 1)[0])]
        stem = p.stem
        d = root / TRASH / p.parent.name
        for v in range(1, 1000):  # nie ueberschreiben: bei Namenskonflikt Nummer anhaengen
            if not (d / f"{stem}{'' if v == 1 else f'_{v:02d}'}{p.suffix.lower()}").exists():
                break
        dest = self._move(p, d, stem if v == 1 else f"{stem}_{v:02d}")
        return {"trashed_to": str(dest)}

    def rename_folder(self, key: str, new_name: str) -> dict:
        d = self.folder(key)
        idx = key.split("/", 1)[0]
        new = d.parent / safe_folder(new_name)
        if new.exists():
            raise StudioError(f"Ordner {new.name} existiert bereits.")
        os.rename(d, new)
        card = _read(new / "card.json")
        if card and card.get("display_name") == d.name.replace("-", " "):
            card["display_name"] = new.name.replace("-", " ")
            _write(new / "card.json", card)
        return {"key": f"{idx}/{new.name}"}

    def age_mode_of(self, path: Path) -> str:
        """Altersmodus der Karte, zu der das Bild gehoert (adult | minor | unspecified)."""
        path = Path(path).resolve()
        if path.parent in self.roots:
            return "unspecified"
        return age_mode(_read(path.parent / "card.json").get("age"))

    def origin_of(self, path: Path) -> str:
        """Herkunft eines Referenzbildes: Bildangabe > Karte des Ordners > vorsichtshalber 'real_photo'."""
        path = Path(path).resolve()
        o = _read(path.with_suffix(".info.json")).get("origin")
        if o in ORIGINS:
            return o
        if path.parent not in self.roots:
            o = _read(path.parent / "card.json").get("origin")
            if o in ORIGINS:
                return o
        return DEFAULT_ORIGIN

    def set_origin(self, path: Path, origin: str) -> None:
        check_origin(origin)
        info = {**_read(path.with_suffix(".info.json")), "origin": origin}
        _write(path.with_suffix(".info.json"), info)

    def set_group(self, path: Path, group: str) -> None:
        """Unterkategorie (z. B. Instrumente) eines Bildes in `<bild>.info.json` setzen; leer = wie Ordner."""
        group = " ".join(str(group).split())[:60]
        info = {**_read(path.with_suffix(".info.json")), "group": group}
        _write(path.with_suffix(".info.json"), info)

    def group_of(self, path: Path) -> str:
        g = _read(path.with_suffix(".info.json")).get("group")
        if g:
            return g
        return _read(path.parent / "card.json").get("group", "") if path.parent not in self.roots else ""

    def create(self, name: str, category: str, fields: dict | None = None) -> dict:
        """Neue (zunaechst bildlose) Karte: legt `<Kategorie-Ordner>/<Name>/card.json` an. Nie ueberschreiben."""
        ri = self.category_root(category)
        folder = self.roots[ri] / safe_folder(name)
        if folder.exists():
            raise StudioError(f"{folder.name} existiert bereits in {self.roots[ri].name}.")
        card = _clean(fields or {}, CARD_FIELDS)
        check_origin(card.get("origin"))        # zuerst pruefen, dann erst den Ordner anlegen
        card = apply_age_rules(card)
        folder.mkdir(parents=True)
        card["display_name"] = " ".join(str(name).split())[:100] or folder.name.replace("-", " ")
        _write(folder / "card.json", card)
        return self.get(f"{ri}/{folder.name}")
