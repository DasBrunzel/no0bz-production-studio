"""Benutzer-Einstellungen der Oberflaeche (config/ui_settings.json, nicht versioniert)."""
import json
import os
from pathlib import Path

from .config import ROOT
from urllib.parse import urlparse

from .errors import StudioError


def check_local_url(url: str) -> str:
    """Nur http://127.0.0.1|localhost|[::1]:PORT, ohne Zugangsdaten, Pfad, Query. Gibt die bereinigte Basis-URL zurueck."""
    try:
        u = urlparse(str(url).strip())
        host, port = u.hostname, u.port
    except ValueError:
        raise StudioError("Ungueltige Adresse.")
    if (u.scheme != "http" or u.username is not None or u.password is not None or host not in ("127.0.0.1", "localhost", "::1")
            or u.path not in ("", "/") or u.params or u.query or u.fragment or not port):
        raise StudioError("Ollama nur lokal: http://127.0.0.1:PORT oder http://localhost:PORT (ohne Zugangsdaten und Pfad).")
    return f"http://{'[::1]' if host == '::1' else host}:{port}"

DEFAULTS = {"expert": False, "vram_gb_override": None, "comfy_extra_args": "", "llm_provider": "none",
            "ollama_url": "http://127.0.0.1:11434", "ollama_model": "", "qc_vision_model": ""}
FILE = ROOT / "config" / "ui_settings.json"


class SettingsStore:
    def __init__(self, file: Path = FILE):
        self.file = Path(file)

    def load(self) -> dict:
        data = {}
        try:
            if self.file.is_file():
                data = json.loads(self.file.read_text("utf-8"))
        except (ValueError, OSError):
            data = {}
        return {**DEFAULTS, **{k: v for k, v in data.items() if k in DEFAULTS}}

    def update(self, changes: dict) -> dict:
        cur = self.load()
        for k, v in changes.items():
            if k not in DEFAULTS:
                continue
            if k == "expert":
                v = bool(v)
            elif k == "vram_gb_override":
                if v in (None, ""):
                    v = None
                else:
                    try:
                        v = float(v)
                    except (TypeError, ValueError):
                        raise StudioError("VRAM muss eine Zahl (GB) sein.")
                    if not 1 <= v <= 512:
                        raise StudioError("VRAM zwischen 1 und 512 GB.")
            elif k == "comfy_extra_args":
                v = " ".join(str(v).split())[:300]
                if any(c in v for c in ";|&`$<>\n"):
                    raise StudioError("Zusatzargumente enthalten ungueltige Zeichen.")
            elif k == "llm_provider":
                if v not in ("none", "ollama"):
                    raise StudioError("llm_provider: none oder ollama.")
            elif k == "ollama_url":
                v = check_local_url(v)
            elif k in ("ollama_model", "qc_vision_model"):
                v = str(v).strip()[:100]
                if any(c in v for c in " ;|&`$<>\n"):
                    raise StudioError("Ungueltiger Modellname.")
                if "cloud" in v.lower():
                    raise StudioError("Cloud-Modelle von Ollama sind nicht erlaubt (Szenentexte wuerden das Geraet verlassen).")
            cur[k] = v
        self.file.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.file.with_name(self.file.name + ".tmp")
        tmp.write_text(json.dumps(cur, indent=1, ensure_ascii=False), "utf-8")
        os.replace(tmp, self.file)
        return cur
