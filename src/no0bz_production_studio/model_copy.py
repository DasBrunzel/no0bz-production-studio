"""Modelle aus einer anderen ComfyUI-Installation in die eigene kopieren (echte Kopie, keine Verknuepfung).

Die Quelle wird nur gelesen. Nichts wird ueberschrieben: Existiert die Datei im Ziel (in models/<Ordner> oder einem Ordner aus
extra_model_paths.yaml), wird sie uebersprungen. Kopiert wird in eine .part-Datei, danach wird die Pruefsumme der Kopie mit der
der Quelle verglichen; erst dann bekommt die Datei ihren Namen. Eine Datei zur Zeit, mit Fortschritt und Abbruch.
"""
import hashlib
import os
import shutil
import threading
import time
from pathlib import Path

from .errors import StudioError
from .model_catalog import model_dirs

EXTENSIONS = (".safetensors", ".gguf", ".sft", ".ckpt", ".pt", ".pth", ".bin", ".onnx")
SKIP_FOLDERS = {"configs", "__pycache__", "custom_nodes"}
CHUNK = 8 << 20


def source_models_dir(source: str | Path) -> tuple[Path, Path | None]:
    """(models-Ordner, ComfyUI-Ordner oder None). Erlaubt: ComfyUI-Ordner oder direkt dessen models-Ordner."""
    src = Path(str(source).strip().strip('"')).expanduser()
    if not str(source).strip() or not src.is_dir():
        raise StudioError("Der Quellordner existiert nicht oder ist kein Ordner.")
    if (src / "models").is_dir():
        return src / "models", src
    if src.name.lower() == "models":
        parent = src.parent
        return src, (parent if (parent / "main.py").is_file() else None)
    raise StudioError("Das ist kein ComfyUI-Ordner: Es gibt darin keinen Unterordner „models“.")


def _norm(p: Path) -> str:
    return os.path.normcase(os.path.realpath(p))


def _same_or_inside(p: Path, root: Path) -> bool:
    a, b = _norm(p), _norm(root)
    return a == b or a.startswith(b + os.sep)


def scan(source: str | Path, comfy_dir: Path | None) -> dict:
    """Modelle der Quelle auflisten und mit dem Ziel abgleichen. Aendert nichts."""
    if not comfy_dir or not (Path(comfy_dir) / "main.py").is_file():
        raise StudioError("Kein ComfyUI-Ordner konfiguriert (Einstellungen -> Pfade), Zielordner unbekannt.")
    comfy_dir = Path(comfy_dir)
    models, src_comfy = source_models_dir(source)
    if _same_or_inside(models, comfy_dir / "models") or _same_or_inside(comfy_dir / "models", models):
        raise StudioError("Quelle und Ziel sind derselbe Modellordner. Waehle eine andere ComfyUI-Installation.")
    # Ordner der Quelle: alle Unterordner von models/ plus die aus extra_model_paths.yaml
    folders: dict[str, list[Path]] = {}
    for d in sorted(models.iterdir()):
        if d.is_dir() and d.name not in SKIP_FOLDERS and not d.name.startswith("."):
            folders[d.name] = [d]
    if src_comfy:
        from .model_catalog import parse_extra_paths
        for k, dirs in parse_extra_paths(src_comfy / "extra_model_paths.yaml").items():
            if k in SKIP_FOLDERS or not k.replace("_", "").isalnum():
                continue
            folders.setdefault(k, [])
            folders[k] += [d for d in dirs if d.is_dir() and _norm(d) not in {_norm(x) for x in folders[k]}]
    items, seen = [], set()
    for folder, dirs in folders.items():
        target_dirs = model_dirs(comfy_dir, folder)
        for d in dirs:
            for f in sorted(d.rglob("*")):
                if not f.is_file() or f.suffix.lower() not in EXTENSIONS or f.name.startswith("."):
                    continue
                rel = f.relative_to(d).as_posix()
                key = (folder, rel)
                if key in seen:
                    continue
                seen.add(key)
                size = f.stat().st_size
                status, existing = "new", None
                for t in target_dirs:
                    cand = t / rel
                    if cand.is_file():
                        existing = cand
                        status = "exists" if cand.stat().st_size == size else "differs"
                        break
                items.append({"folder": folder, "rel": rel, "size": size, "status": status,
                              "existing": str(existing) if existing else None, "path": str(f)})
    new = [i for i in items if i["status"] == "new"]
    return {"source": str(models), "target": str(comfy_dir / "models"), "items": items, "new_count": len(new),
            "new_bytes": sum(i["size"] for i in new)}


def free_bytes(path: Path) -> int:
    p = Path(path)
    while not p.exists() and p != p.parent:
        p = p.parent
    return shutil.disk_usage(p).free


def _sha256(path: Path, check_cancel=None, on_bytes=None) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while True:
            if check_cancel:
                check_cancel()
            chunk = f.read(CHUNK)
            if not chunk:
                break
            h.update(chunk)
            if on_bytes:
                on_bytes(len(chunk))
    return h.hexdigest()


class CopyManager:
    """Ein Kopiervorgang gleichzeitig (mehrere Dateien nacheinander)."""

    def __init__(self):
        self._lock = threading.Lock()
        self._cancel = threading.Event()
        self.state: dict = {"state": "idle"}

    def busy(self) -> bool:
        return self.state.get("state") == "running"

    def cancel(self) -> bool:
        if self.busy():
            self._cancel.set()
            return True
        return False

    def start(self, plan: dict, selected: list[dict], verify: bool = True) -> dict:
        """plan = scan()-Ergebnis, selected = [{folder, rel}]. Nur Eintraege aus dem Scan mit Status 'new' werden kopiert."""
        with self._lock:
            if self.busy():
                raise StudioError("Es laeuft bereits ein Kopiervorgang.")
            want = {(str(x.get("folder")), str(x.get("rel"))) for x in selected}
            todo = [i for i in plan["items"] if (i["folder"], i["rel"]) in want and i["status"] == "new"]
            if not todo:
                raise StudioError("Nichts zu kopieren: Die gewaehlten Dateien sind schon vorhanden oder nicht auswaehlbar.")
            need = sum(i["size"] for i in todo)
            target = Path(plan["target"])
            free = free_bytes(target)
            if free < need * 1.02:
                raise StudioError(f"Zu wenig Speicherplatz: {free / 2**30:.1f} GB frei, {need * 1.02 / 2**30:.1f} GB noetig.")
            self._cancel.clear()
            self.state = {"state": "running", "phase": "copy", "files": len(todo), "index": 0, "file": todo[0]["rel"],
                          "folder": todo[0]["folder"], "done": 0, "total": need, "speed_mb_s": 0.0, "started": time.time(),
                          "copied": [], "failed": [], "verify": bool(verify), "error": None}
            threading.Thread(target=self._run, args=(todo, target, bool(verify)), daemon=True).start()
            return dict(self.state)

    def _check(self):
        if self._cancel.is_set():
            raise StudioError("Abgebrochen.")

    def _run(self, todo, target: Path, verify: bool):
        st = self.state
        t0 = time.time()
        try:
            for n, it in enumerate(todo, 1):
                self._check()
                st.update(index=n, file=it["rel"], folder=it["folder"], phase="copy")
                dest = target / it["folder"] / it["rel"]
                part = dest.with_name(dest.name + ".part")
                base = st["done"]
                try:
                    if dest.exists():
                        st["failed"].append({"file": it["rel"], "folder": it["folder"], "error": "Ziel existiert inzwischen, uebersprungen."})
                        st["done"] += it["size"]
                        continue
                    dest.parent.mkdir(parents=True, exist_ok=True)
                    h = hashlib.sha256()
                    with open(it["path"], "rb") as src, open(part, "wb") as out:
                        while True:
                            self._check()
                            chunk = src.read(CHUNK)
                            if not chunk:
                                break
                            out.write(chunk)
                            h.update(chunk)
                            st["done"] += len(chunk)
                            st["speed_mb_s"] = round((st["done"]) / 2**20 / max(time.time() - t0, 0.1), 1)
                    if part.stat().st_size != it["size"]:
                        raise StudioError("Die Kopie hat eine andere Groesse als das Original.")
                    if verify:
                        st["phase"] = "verify"
                        if _sha256(part, self._check) != h.hexdigest():
                            raise StudioError("Pruefsumme der Kopie stimmt nicht mit dem Original ueberein: Kopie verworfen.")
                    if dest.exists():
                        raise StudioError("Ziel ist waehrenddessen entstanden, nichts ueberschrieben.")
                    shutil.copystat(it["path"], part, follow_symlinks=True)
                    part.replace(dest)
                    st["copied"].append({"file": it["rel"], "folder": it["folder"], "size": it["size"], "verified": verify})
                except StudioError as e:
                    part.unlink(missing_ok=True)
                    if self._cancel.is_set():
                        raise
                    st["failed"].append({"file": it["rel"], "folder": it["folder"], "error": str(e)})
                    st["done"] = base + it["size"]
                except OSError as e:
                    part.unlink(missing_ok=True)
                    st["failed"].append({"file": it["rel"], "folder": it["folder"], "error": f"Dateifehler: {e.strerror or e}"})
                    st["done"] = base + it["size"]
            st["state"] = "done" if not st["failed"] else "error"
            if st["failed"]:
                st["error"] = f"{len(st['failed'])} von {len(todo)} Dateien konnten nicht kopiert werden."
        except StudioError as e:
            st.update(state="cancelled" if self._cancel.is_set() else "error", error=None if self._cancel.is_set() else str(e))
        except Exception as e:  # unerwartet: sichtbar machen statt haengen bleiben
            st.update(state="error", error=f"Unerwarteter Fehler: {e}")
        st["elapsed"] = round(time.time() - st["started"])
