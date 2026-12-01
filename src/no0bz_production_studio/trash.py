"""Papierkorb: Bilder werden nie sofort geloescht, sondern nach `<Ordner>/_papierkorb/` verschoben.

Endgueltig geloescht wird nur durch `empty_trash` (mit getippter Bestaetigung in der Oberflaeche).
Begleitdateien (`.json`, `.info.json`, `.review.json`) wandern mit.
"""
import os
import shutil
from datetime import datetime
from pathlib import Path

from .review import IMAGE_SUFFIXES

TRASH = "_papierkorb"
COMPANIONS = (".json", ".info.json", ".review.json", ".mp4", ".webm", ".mov")
CONFIRM_PURGE = "ALLES LOESCHEN"
CONFIRM_EMPTY = "PAPIERKORB LEEREN"


def _unique(dest_dir: Path, stem: str, suffix: str) -> str:
    """Freien Namen suchen. Begleitdateien teilen sich den Stamm (a.png und a.jpg haben beide a.json):
    deshalb muss JEDE Datei `<stem>.*` im Zielordner fehlen, nicht nur die gleichnamige Bilddatei."""
    def taken(st: str) -> bool:
        return any(dest_dir.glob(glob_escape(st) + ".*"))
    n = 1
    while taken(stem if n == 1 else f"{stem}_{n:02d}"):
        n += 1
    return stem if n == 1 else f"{stem}_{n:02d}"


def glob_escape(name: str) -> str:
    import glob
    return glob.escape(name)


def move_to_trash(root: Path, p: Path, bucket: str = "") -> Path:
    """Bild `p` (unter `root`) samt Begleitdateien in `<root>/_papierkorb/[bucket/]<relativer Ordner>/` verschieben."""
    root, p = Path(root).resolve(), Path(p).resolve()
    rel_parent = p.parent.relative_to(root)
    dest_dir = root / TRASH / bucket / rel_parent
    dest_dir.mkdir(parents=True, exist_ok=True)
    stem = _unique(dest_dir, p.stem, p.suffix)
    comps = [p.with_name(p.stem + c) for c in COMPANIONS if p.with_name(p.stem + c).is_file()]
    dest = dest_dir / (stem + p.suffix)
    targets = [dest] + [dest_dir / (stem + c.name[len(p.stem):]) for c in comps]
    if any(t.exists() for t in targets):  # darf nach _unique nie passieren; im Zweifel lieber abbrechen als ueberschreiben
        raise FileExistsError(f"Papierkorb: {dest_dir} enthaelt schon eine Zieldatei, nichts verschoben.")
    shutil.move(str(p), str(dest))
    for c, t in zip(comps, targets[1:]):
        shutil.move(str(c), str(t))
    return dest


def move_folder_to_trash(root: Path, folder: Path) -> int:
    """Ganzen Ordner (Bilder, Begleitdateien, card.json) nach `<root>/_papierkorb/<Zeitstempel>-karte/<Ordner>/` verschieben.
    Gibt die Anzahl der Dateien zurueck."""
    root, folder = Path(root).resolve(), Path(folder).resolve()
    if folder.parent != root:
        raise ValueError("Nur direkte Unterordner des Referenzordners.")
    n = sum(len(fs) for _dp, _dn, fs in os.walk(folder))
    bucket = root / TRASH / (datetime.now().strftime("%Y%m%d-%H%M%S") + "-karte")
    bucket.mkdir(parents=True, exist_ok=True)
    dest = bucket / folder.name
    k = 1
    while dest.exists():
        k += 1
        dest = bucket / f"{folder.name}_{k:02d}"
    shutil.move(str(folder), str(dest))
    return n


def _walk_images(root: Path):
    for dp, dn, files in os.walk(root):
        dn[:] = [d for d in dn if not d.startswith("_")]
        for f in files:
            if Path(f).suffix.lower() in IMAGE_SUFFIXES:
                yield Path(dp) / f


def _walk_meta(root: Path):
    for dp, dn, files in os.walk(root):
        dn[:] = [d for d in dn if not d.startswith("_")]
        for f in files:
            if f == "card.json" or f.endswith(".info.json"):
                yield Path(dp) / f


def _prune_empty(root: Path):
    for dp, dn, files in os.walk(root, topdown=False):
        d = Path(dp)
        if d != root and not d.name.startswith("_") and not any(d.iterdir()):
            d.rmdir()


def purge_preview(data_dir: Path, ref_roots: list[Path]) -> dict:
    return {"results": sum(1 for _ in _walk_images(data_dir)) if Path(data_dir).is_dir() else 0,
            "references": [{"folder": str(r), "images": sum(1 for _ in _walk_images(r)) if r.is_dir() else 0} for r in ref_roots],
            "cards": sum(sum(1 for _ in _walk_meta(r)) for r in ref_roots if r.is_dir())}


def purge(scope: str, data_dir: Path, ref_roots: list[Path]) -> int:
    """scope: results | references | cards. Verschiebt in den Papierkorb, gibt die Anzahl Dateien zurueck."""
    bucket = datetime.now().strftime("%Y%m%d-%H%M%S") + "-" + scope
    n = 0
    if scope == "results" and Path(data_dir).is_dir():
        data_dir = Path(data_dir).resolve()
        for p in list(_walk_images(data_dir)):
            move_to_trash(data_dir, p, bucket)
            n += 1
        _prune_empty(data_dir)
    elif scope == "references":
        for r in ref_roots:
            if r.is_dir():
                for p in list(_walk_images(r)):
                    move_to_trash(r, p, bucket)
                    n += 1
                _prune_empty(r.resolve())
    elif scope == "cards":
        for r in ref_roots:
            if r.is_dir():
                r = r.resolve()
                for f in list(_walk_meta(r)):
                    dest_dir = r / TRASH / bucket / f.parent.relative_to(r)
                    dest_dir.mkdir(parents=True, exist_ok=True)
                    shutil.move(str(f), str(dest_dir / f.name))
                    n += 1
    return n


def trash_info(roots: list[Path]) -> list[dict]:
    out = []
    for r in roots:
        t = Path(r) / TRASH
        files = size = 0
        if t.is_dir():
            for dp, _dn, fs in os.walk(t):
                for f in fs:
                    files += 1
                    size += (Path(dp) / f).stat().st_size
        out.append({"folder": str(r), "files": files, "mb": round(size / 2**20, 1)})
    return out


def empty_trash(roots: list[Path]) -> int:
    """ENDGUELTIG loeschen. Nur die `_papierkorb`-Ordner der uebergebenen Wurzeln."""
    n = 0
    for r in roots:
        t = Path(r) / TRASH
        if t.is_dir() and t.name == TRASH and t.parent.resolve() == Path(r).resolve():
            n += sum(len(fs) for _dp, _dn, fs in os.walk(t))
            shutil.rmtree(t)
    return n
