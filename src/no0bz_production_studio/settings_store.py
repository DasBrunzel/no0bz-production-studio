"""Benutzer-Einstellungen der Oberflaeche (config/ui_settings.json, nicht versioniert)."""
import json
import os
from pathlib import Path

from .config import ROOT
from .errors import StudioError

DEFAULTS = {"expert": False, "vram_gb_override": None, "comfy_extra_args": "", "llm_provider": "none",
            "ollama_url": "http://127.0.0.1:11434", "ollama_model": ""}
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
                v = str(v).strip().rstrip("/")
                if not v.startswith(("http://127.0.0.1", "http://localhost")):
                    raise StudioError("Ollama nur lokal (http://127.0.0.1:PORT oder http://localhost:PORT).")
            elif k == "ollama_model":
                v = str(v).strip()[:100]
                if any(c in v for c in " ;|&`$<>\n"):
                    raise StudioError("Ungueltiger Modellname.")
            cur[k] = v
        self.file.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.file.with_name(self.file.name + ".tmp")
        tmp.write_text(json.dumps(cur, indent=1, ensure_ascii=False), "utf-8")
        os.replace(tmp, self.file)
        return cur
