"""Ergebnisverwaltung: Bild + Sidecar-JSON, niemals ueberschreiben."""
import hashlib
import json
from datetime import datetime
from pathlib import Path


def sha256_file(path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


class ResultStore:
    def __init__(self, root: Path):
        self.root = Path(root)

    def save(self, project: str, name: str, image_bytes: bytes, meta: dict, suffix: str = ".png") -> Path:
        """Legt <root>/<project>/<datum>/<name>_vNN.png an (exklusiv, Version wird hochgezaehlt)."""
        folder = self.root / _safe(project) / datetime.now().strftime("%Y-%m-%d")
        folder.mkdir(parents=True, exist_ok=True)
        for v in range(1, 1000):
            img = folder / f"{_safe(name)}_v{v:02d}{suffix}"
            try:
                with open(img, "xb") as f:  # 'x' = schlaegt fehl, wenn die Datei existiert
                    f.write(image_bytes)
            except FileExistsError:
                continue
            meta = dict(meta, saved_at=datetime.now().isoformat(timespec="seconds"), image=img.name)
            with open(img.with_suffix(".json"), "x", encoding="utf-8") as f:
                json.dump(meta, f, indent=1, ensure_ascii=False)
            return img
        raise RuntimeError("Keine freie Versionsnummer.")


def _safe(s: str) -> str:
    return "".join(c if c.isalnum() or c in "-_" else "_" for c in s) or "unnamed"
