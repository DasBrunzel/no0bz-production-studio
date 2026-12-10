"""Freigabe und QC-Daten pro Bild in einer eigenen Datei `<bild>.review.json`.

Bild und Sidecar-JSON der Engine bleiben unveraendert. Ein Bild gilt nur dann als freigegeben,
wenn der Benutzer `set_status` bewusst mit "approved" aufruft; es gibt keinen automatischen Pfad.
"""
import json
import os
from datetime import datetime
from pathlib import Path

from .errors import StudioError

STATUSES = ("unreviewed", "approved", "rejected")
IMAGE_SUFFIXES = {".png", ".jpg", ".jpeg", ".webp"}
VIDEO_SUFFIXES = (".mp4", ".webm", ".mov")
# Feste Stichwoerter fuer den Ablehnungsgrund (freiwillig, Mehrfachauswahl). Ausgewertet von scripts/qc_eval_real.py;
# die Oberflaeche fuehrt dieselbe Liste in frontend/src/lib/labels.js (Test prueft die Gleichheit).
REJECT_REASONS = ("Text", "unscharf", "Gesicht falsch", "abgeschnitten", "Hände/Anatomie", "Ort falsch",
                  "Kleidung falsch", "Objekt falsch", "Stil", "Belichtung", "Geschmack", "Sonstiges")


def clean_reasons(reasons) -> list[str]:
    """Nur bekannte Stichwoerter, ohne Doppelte, in fester Reihenfolge; Unbekanntes ist ein Fehler."""
    if not isinstance(reasons, (list, tuple)):
        raise StudioError("Stichwörter müssen als Liste kommen.")
    bad = [r for r in reasons if r not in REJECT_REASONS]
    if bad:
        raise StudioError(f"Unbekanntes Stichwort: {', '.join(map(str, bad))}. Erlaubt: {', '.join(REJECT_REASONS)}")
    return [r for r in REJECT_REASONS if r in reasons]


class ReviewStore:
    def __init__(self, data_dir: Path):
        self.root = Path(data_dir).resolve()

    # --- Pfade ---
    def resolve(self, rel: str) -> Path:
        """Relativer Bildpfad -> absoluter Pfad, garantiert innerhalb des Datenordners."""
        p = (self.root / rel).resolve()
        if self.root not in p.parents or p.suffix.lower() not in IMAGE_SUFFIXES or not p.is_file():
            raise StudioError("Unbekanntes Bild.")
        return p

    def video_of(self, p: Path) -> Path | None:
        """Zum Vorschaubild gehoerender Clip (gleicher Name, anderer Suffix), falls vorhanden."""
        for s in VIDEO_SUFFIXES:
            v = p.with_suffix(s)
            if v.is_file():
                return v
        return None

    def rel(self, p: Path) -> str:
        return p.resolve().relative_to(self.root).as_posix()

    @staticmethod
    def sidecar(p: Path) -> Path:
        return p.with_suffix(".json")

    @staticmethod
    def review_file(p: Path) -> Path:
        return p.with_suffix(".review.json")

    # --- Lesen ---
    def _read(self, f: Path) -> dict:
        try:
            return json.loads(f.read_text("utf-8")) if f.is_file() else {}
        except ValueError:
            return {}

    def item(self, p: Path, full: bool = False) -> dict:
        meta, rev = self._read(self.sidecar(p)), self._read(self.review_file(p))
        out = {
            "path": self.rel(p), "name": p.name, "project": p.relative_to(self.root).parts[0],
            "status": rev.get("status", "unreviewed"), "note": rev.get("note", ""),
            "reasons": [r for r in (rev.get("reasons") or []) if r in REJECT_REASONS],
            "engine": meta.get("engine"), "workflow": (meta.get("workflow") or {}).get("id"),
            "format": meta.get("format"), "seed": meta.get("seed"),
            "saved_at": meta.get("saved_at") or datetime.fromtimestamp(p.stat().st_mtime).isoformat(timespec="seconds"),
            "qc_similarity": ((rev.get("qc_face") or {}).get("mean_similarity")),
            "warnings": meta.get("warnings", []),
            "video": self.video_of(p) is not None,
            "production": [x.get("id") for x in (rev.get("production") or []) if isinstance(x, dict)],
        }
        if full:
            out.update(meta=meta, review=rev)
        return out

    def list(self) -> list[dict]:
        items = []
        if not self.root.is_dir():
            return items
        for dp, dn, files in os.walk(self.root):
            dn[:] = [d for d in dn if not d.startswith("_")]  # _export u. a. nicht als Ergebnis zaehlen
            for fn in files:
                p = Path(dp) / fn
                if p.suffix.lower() in IMAGE_SUFFIXES:
                    items.append(self.item(p))
        return sorted(items, key=lambda i: i["saved_at"], reverse=True)

    # --- Schreiben (nur review.json; nie Bild oder Sidecar) ---
    def _write(self, p: Path, rev: dict) -> None:
        rev["updated_at"] = datetime.now().isoformat(timespec="seconds")
        f = self.review_file(p)
        tmp = f.with_name(f.name + ".tmp")
        tmp.write_text(json.dumps(rev, indent=1, ensure_ascii=False), "utf-8")
        os.replace(tmp, f)

    def set_status(self, rel: str, status: str | None, note: str | None = None, reasons: "list[str] | None" = None) -> dict:
        """`reasons` = Stichwoerter zur Ablehnung; None laesst vorhandene stehen. Bei Freigabe/ungeprueft werden sie
        geleert (sie bleiben in der Historie der Ablehnung erhalten)."""
        if status is not None and status not in STATUSES:
            raise StudioError(f"Ungueltiger Status '{status}'. Erlaubt: {', '.join(STATUSES)}")
        if reasons is not None:
            reasons = clean_reasons(reasons)
        p = self.resolve(rel)
        rev = self._read(self.review_file(p))
        if status is not None:  # nur Notiz speichern, wenn kein Status gesetzt wird
            entry = {"status": status, "at": datetime.now().isoformat(timespec="seconds")}
            if status == "rejected" and reasons:
                entry["reasons"] = reasons
            rev.setdefault("history", []).append(entry)
            rev["status"] = status
            if status != "rejected":
                rev.pop("reasons", None)
            elif reasons is not None:
                rev["reasons"] = reasons
        elif reasons is not None and rev.get("status") == "rejected":
            rev["reasons"] = reasons
        else:
            rev.setdefault("status", "unreviewed")
        if note is not None:
            rev["note"] = note[:2000]
        self._write(p, rev)
        return self.item(p, full=True)

    def set_extra(self, rel: str, key: str, value) -> dict:
        """Weitere Messwerte/Markierungen (z. B. `qc_faces`) in der review.json ablegen."""
        p = self.resolve(rel)
        rev = self._read(self.review_file(p))
        rev.setdefault("status", "unreviewed")
        rev[key] = value
        self._write(p, rev)
        return self.item(p, full=True)

    def set_qc(self, rel: str, qc: dict) -> dict:
        p = self.resolve(rel)
        rev = self._read(self.review_file(p))
        rev.setdefault("status", "unreviewed")
        rev["qc_face"] = qc
        self._write(p, rev)
        return self.item(p, full=True)
