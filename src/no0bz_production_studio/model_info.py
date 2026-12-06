"""Modell-Angaben fuers Protokoll (meta["model_files"]): Datei, tatsaechliche Groesse, SHA-256 und woher der Hash stammt.

Kein Hashen grosser Dateien vor einem Auftrag: Passt die Groesse auf der Platte zum Katalogeintrag, gilt der Katalog-Hash
(beim Download bzw. mit der Quelle geprueft). Sonst wird bis `MAX_HASH_BYTES` gehasht (Ergebnis zwischengespeichert nach
Pfad, Groesse und Aenderungszeit); groessere Dateien ohne Katalog-Hash bleiben ohne Hash. Nichts wird geraten, nichts bricht einen Auftrag ab.
"""
from __future__ import annotations

import json
from pathlib import Path

from .model_catalog import find_installed, load_catalog
from .results import sha256_file

MAX_HASH_BYTES = 3 * 1024 ** 3
INFO_VERSION = 1


class ModelInfo:
    def __init__(self, comfy_dir: Path | None = None, cache_file: Path | None = None, catalog: list[dict] | None = None):
        self.comfy_dir = Path(comfy_dir) if comfy_dir else None
        self.cache_file = Path(cache_file) if cache_file else None
        self._catalog = catalog
        self._cache: dict | None = None

    def _entries(self) -> dict[str, dict]:
        if self._catalog is None:
            try:
                self._catalog = load_catalog()
            except Exception:
                self._catalog = []
        return {e["file"]: e for e in self._catalog}

    def _load_cache(self) -> dict:
        if self._cache is None:
            try:
                self._cache = json.loads(self.cache_file.read_text("utf-8")) if self.cache_file and self.cache_file.is_file() else {}
            except (OSError, ValueError):
                self._cache = {}
        return self._cache

    def _hash(self, path: Path, st) -> str:
        cache = self._load_cache()
        key = str(path)
        c = cache.get(key)
        if c and c.get("size") == st.st_size and c.get("mtime_ns") == st.st_mtime_ns:
            return c["sha256"]
        h = sha256_file(path)
        cache[key] = {"size": st.st_size, "mtime_ns": st.st_mtime_ns, "sha256": h}
        if self.cache_file:
            try:
                self.cache_file.parent.mkdir(parents=True, exist_ok=True)
                self.cache_file.write_text(json.dumps(cache, indent=1), "utf-8")
            except OSError:
                pass
        return h

    def describe(self, files: list[str]) -> list[dict]:
        entries = self._entries()
        out = []
        for f in files:
            e = entries.get(f)
            row = {"file": f, "size": None, "sha256": None, "hash_source": None}
            try:
                path = find_installed(self.comfy_dir, e) if (e and self.comfy_dir) else None
                if path is not None:
                    st = path.stat()
                    row["size"] = st.st_size
                    if e.get("sha256") and e.get("size") == st.st_size:
                        row["sha256"], row["hash_source"] = e["sha256"], "catalog+size"
                    elif st.st_size <= MAX_HASH_BYTES:
                        row["sha256"], row["hash_source"] = self._hash(path, st), "computed"
                    else:
                        row["note"] = "Datei zu gross zum Hashen und Groesse passt nicht zum Katalog"
                elif e and e.get("sha256"):
                    row["note"] = "Datei nicht gefunden: Katalog-Hash nicht geprueft"
                    row["catalog_sha256"] = e["sha256"]
            except Exception as ex:   # nie einen Auftrag abbrechen
                row["note"] = f"nicht ermittelbar: {str(ex)[:120]}"
            out.append(row)
        return out
