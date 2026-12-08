"""Modell-Katalog: Quellen der Workflow-Modelle, Installationsstatus und Download mit Pruefsumme.

Downloads nur nach ausdruecklicher Bestaetigung, nur von huggingface.co und github.com (Weiterleitungen auf deren Datei-Server),
mit Pruefung von Platz und SHA-256, nie ueberschreibend. Civitai-Dateien sind nur "manuell" gefuehrt.
"""
import hashlib
import json
import shutil
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

from . import hf_token
from .config import ROOT
from .errors import StudioError

CATALOG_FILE = ROOT / "workflows" / "models_catalog.json"
ALLOWED_START = ("huggingface.co", "github.com")
ALLOWED_DOMAINS = ("huggingface.co", "hf.co", "github.com", "githubusercontent.com")  # inkl. Unterdomains (cdn-lfs.hf.co ...)


def load_catalog(file: Path = CATALOG_FILE) -> list[dict]:
    return json.loads(Path(file).read_text("utf-8"))["models"]


def parse_extra_paths(yaml_file: Path) -> dict[str, list[Path]]:
    """Minimaler Leser fuer extra_model_paths.yaml (base_path + 'ordner: wert' bzw. mehrzeilig mit '|')."""
    out: dict[str, list[Path]] = {}
    if not Path(yaml_file).is_file():
        return out
    base, key, multi = None, None, False
    lines = Path(yaml_file).read_text("utf-8").splitlines()
    entries = []
    for raw in lines:
        if not raw.strip() or raw.lstrip().startswith("#"):
            continue
        indent = len(raw) - len(raw.lstrip())
        t = raw.strip()
        if indent == 0:
            base, key, multi = None, None, False
            entries.append({"base": None, "items": {}})
        elif multi and indent > 4 and ":" not in t:
            entries[-1]["items"].setdefault(key, []).append(t)
        elif ":" in t:
            k, _, v = t.partition(":")
            k, v = k.strip(), v.strip()
            if k == "base_path":
                entries[-1]["base"] = v
            elif v in ("|", "|-", ">"):
                key, multi = k, True
                entries[-1]["items"][k] = []
            elif v:
                entries[-1]["items"][k] = [v]
                key, multi = k, False
    for e in entries:
        if not e["base"]:
            continue
        for k, vals in e["items"].items():
            for v in vals:
                out.setdefault(k, []).append((Path(e["base"]).expanduser() / v))
    return out


CUSTOM_NODE_PREFIX = "(Custom Node) "


def model_dirs(comfy_dir: Path | None, folder: str) -> list[Path]:
    """Alle Ordner, in denen ComfyUI Dateien dieses Typs sucht (eigener models/ + extra_model_paths.yaml)."""
    dirs = []
    if comfy_dir and folder.startswith(CUSTOM_NODE_PREFIX):  # Dateien eines Custom Nodes: custom_nodes/<Rest>
        return [Path(comfy_dir) / "custom_nodes" / folder[len(CUSTOM_NODE_PREFIX):]]
    if comfy_dir:
        dirs.append(Path(comfy_dir) / "models" / folder)
        dirs += parse_extra_paths(Path(comfy_dir) / "extra_model_paths.yaml").get(folder, [])
    seen, out = set(), []
    for d in dirs:
        if str(d) not in seen:
            seen.add(str(d))
            out.append(d)
    return out


def find_installed(comfy_dir: Path | None, entry: dict) -> Path | None:
    names = [entry["file"]]
    for d in model_dirs(comfy_dir, entry["folder"]):
        for n in names:
            p = d / n
            if p.is_file():
                return p
    return None


def target_dir(comfy_dir: Path | None, entry: dict) -> Path:
    if not comfy_dir or not (Path(comfy_dir) / "main.py").is_file():
        raise StudioError("Kein ComfyUI-Ordner konfiguriert (Einstellungen -> Pfade), Zielordner unbekannt.")
    if entry["folder"].startswith(CUSTOM_NODE_PREFIX):
        return Path(comfy_dir) / "custom_nodes" / entry["folder"][len(CUSTOM_NODE_PREFIX):]
    return Path(comfy_dir) / "models" / entry["folder"]


def allowed_url(url: str, start: bool = False) -> bool:
    p = urllib.parse.urlparse(url)
    h = (p.hostname or "").lower()
    if p.scheme != "https" or p.username or p.password:
        return False
    if start:
        return h in ALLOWED_START
    return any(h == d or h.endswith("." + d) for d in ALLOWED_DOMAINS)


class _SafeRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        if not allowed_url(newurl):
            raise StudioError(f"Weiterleitung auf nicht erlaubten Server abgelehnt: {urllib.parse.urlparse(newurl).hostname}")
        new = super().redirect_request(req, fp, code, msg, headers, newurl)
        if new is not None and not hf_token.is_hf_host(urllib.parse.urlparse(newurl).hostname):
            new.remove_header("Authorization")  # Token nie an CDN- oder GitHub-Server weitergeben
        return new


class DownloadManager:
    """Ein Download gleichzeitig, mit Fortschritt, Abbruch, Pruefsumme."""

    def __init__(self, token_fn=None):
        self._lock = threading.Lock()
        self.state: dict = {"state": "idle"}
        self._cancel = threading.Event()
        self._token_fn = token_fn  # liefert den Hugging-Face-Token oder None

    def busy(self) -> bool:
        return self.state.get("state") == "running"

    def start(self, entry: dict, dest_dir: Path, opener=None) -> dict:
        with self._lock:
            if self.busy():
                raise StudioError("Es laeuft bereits ein Download.")
            if entry.get("kind") == "manual" or not entry.get("url"):
                raise StudioError("Dieses Modell muss manuell heruntergeladen werden (siehe Hinweis).")
            if not allowed_url(entry["url"], start=True):
                raise StudioError("Quelle nicht erlaubt (nur huggingface.co und github.com).")
            dest = Path(dest_dir) / entry["file"]
            if dest.exists():
                raise StudioError(f"{entry['file']} existiert bereits, es wird nichts ueberschrieben.")
            dest_dir.mkdir(parents=True, exist_ok=True)
            free = shutil.disk_usage(dest_dir).free
            need = int(entry.get("size", 0) * 1.02)
            if need and free < need:
                raise StudioError(f"Zu wenig Speicherplatz: {free / 2**30:.1f} GB frei, {need / 2**30:.1f} GB noetig.")
            self._cancel.clear()
            self.state = {"state": "running", "id": entry["file"], "file": entry["file"], "done": 0, "total": entry.get("size", 0),
                          "speed_mb_s": 0.0, "started": time.time(), "error": None, "dest": str(dest)}
            threading.Thread(target=self._run, args=(entry, dest, opener), daemon=True).start()
            return dict(self.state)

    def cancel(self) -> bool:
        if self.busy():
            self._cancel.set()
            return True
        return False

    def _run(self, entry, dest: Path, opener):
        part = dest.with_name(dest.name + ".part")
        st = self.state
        h = hashlib.sha256()
        try:
            op = opener or urllib.request.build_opener(_SafeRedirect)
            req = urllib.request.Request(entry["url"], headers={"User-Agent": "no0bz-production-studio"})
            token = self._token_fn() if self._token_fn else None
            if token and hf_token.is_hf_host(urllib.parse.urlparse(entry["url"]).hostname):
                req.add_header("Authorization", f"Bearer {token}")
                st["with_token"] = True
            t0, last = time.time(), time.time()
            with op.open(req, timeout=60) as r, open(part, "wb") as f:
                total = int(r.headers.get("Content-Length") or st["total"] or 0)
                st["total"] = total or st["total"]
                free = shutil.disk_usage(dest.parent).free
                if st["total"] and free < st["total"] * 1.02:
                    raise StudioError(f"Zu wenig Speicherplatz: {free / 2**30:.1f} GB frei, {st['total'] * 1.02 / 2**30:.1f} GB noetig.")
                while True:
                    if self._cancel.is_set():
                        raise StudioError("Abgebrochen.")
                    chunk = r.read(1 << 20)
                    if not chunk:
                        break
                    f.write(chunk)
                    h.update(chunk)
                    st["done"] += len(chunk)
                    now = time.time()
                    if now - last > 1:
                        st["speed_mb_s"] = round(st["done"] / 2**20 / max(now - t0, 0.1), 1)
                        last = now
            if st["total"] and st["done"] != st["total"]:
                raise StudioError(f"Unvollstaendig: {st['done']} von {st['total']} Bytes.")
            want = (entry.get("sha256") or "").lower()
            if want and h.hexdigest() != want:
                raise StudioError("Pruefsumme stimmt nicht: Datei wurde verworfen.")
            if dest.exists():
                raise StudioError("Zieldatei ist waehrenddessen entstanden, nichts ueberschrieben.")
            part.replace(dest)
            st.update(state="done", sha256_ok=bool(want))
        except Exception as e:
            part.unlink(missing_ok=True)
            msg = str(e)
            if isinstance(e, urllib.error.HTTPError):
                msg = {401: "Hugging Face verlangt eine Anmeldung: Token eintragen und die Lizenz des Modells auf huggingface.co annehmen.",
                       403: "Zugriff verweigert: Lizenz auf huggingface.co annehmen oder einen Token mit Leserechten eintragen.",
                       404: "Datei nicht gefunden (Adresse pruefen).", 429: "Zu viele Anfragen: kurz warten oder einen Token eintragen."
                       }.get(e.code, f"Server meldet Fehler {e.code}.")
            st.update(state="cancelled" if self._cancel.is_set() else "error", error=None if self._cancel.is_set() else msg)
        st["elapsed"] = round(time.time() - st["started"])


# Ordner, in die eigene Adressen laden duerfen (Unterordner von ComfyUI/models).
CUSTOM_FOLDERS = ("checkpoints", "diffusion_models", "unet", "loras", "vae", "text_encoders", "clip", "clip_vision", "controlnet",
                  "upscale_models", "embeddings", "style_models", "model_patches", "latent_upscale_models", "audio_encoders")
CUSTOM_EXT = (".safetensors", ".gguf", ".sft")  # keine Pickle-Formate (.ckpt/.pt/.pth) ueber freie Adressen
BAD_NAME_CHARS = chr(92) + '/:*?"<>|' + chr(0)


def custom_entry(url: str, folder: str, file: str | None = None) -> dict:
    """Katalogeintrag fuer eine frei eingegebene Hugging-Face-Adresse (ohne Pruefsumme). Prueft Quelle, Ordner und Dateinamen."""
    url = str(url or "").strip()
    u = urllib.parse.urlparse(url)
    if u.scheme != "https" or not hf_token.is_hf_host(u.hostname) or u.username or u.password or u.query and "download" not in u.query:
        raise StudioError("Eigene Adressen: nur https://huggingface.co/… (Datei-Link, „resolve“ oder „blob“).")
    parts = [x for x in u.path.split("/") if x]
    if len(parts) < 5 or parts[2] not in ("resolve", "blob"):
        raise StudioError("Das ist kein Datei-Link. Er muss so aussehen: https://huggingface.co/BENUTZER/REPO/resolve/main/DATEI.safetensors")
    parts[2] = "resolve"
    clean = f"https://{u.hostname}/" + "/".join(urllib.parse.quote(urllib.parse.unquote(x), safe="") for x in parts)
    name = (file or urllib.parse.unquote(parts[-1])).strip()
    if (not name or name != Path(name).name or name.startswith(".") or any(c in BAD_NAME_CHARS or ord(c) < 32 for c in name)
            or not name.lower().endswith(CUSTOM_EXT)):
        raise StudioError(f"Dateiname ungueltig oder Format nicht erlaubt (nur {', '.join(CUSTOM_EXT)}).")
    if folder not in CUSTOM_FOLDERS:
        raise StudioError("Unbekannter Zielordner.")
    return {"file": name, "folder": folder, "url": clean, "kind": "custom", "size": 0, "sha256": ""}
