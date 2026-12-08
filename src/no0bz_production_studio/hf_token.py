"""Hugging-Face-Zugangstoken (optional): hoehere Limits und lizenzpflichtige Modelle.

Gespeichert wird er nur lokal in `config/hf_token.local.json` (durch .gitignore ausgeschlossen, Rechte 600 soweit moeglich).
Reihenfolge: gespeicherte Datei, dann Umgebung (HF_TOKEN, HUGGING_FACE_HUB_TOKEN).
Der Token wird nie zurueckgegeben, nie geloggt und nur an huggingface.co bzw. hf.co gesendet (nicht an Weiterleitungsziele).
"""
import json
import os
import re
from pathlib import Path

from .config import ROOT
from .errors import StudioError

FILE = ROOT / "config" / "hf_token.local.json"
ENV_NAMES = ("HF_TOKEN", "HUGGING_FACE_HUB_TOKEN")
HF_HOSTS = ("huggingface.co", "hf.co")
_VALID = re.compile(r"^hf_[A-Za-z0-9_\-]{8,200}$")


def is_hf_host(host: str | None) -> bool:
    return (host or "").lower() in HF_HOSTS


def check(token: str) -> str:
    t = str(token or "").strip()
    if not _VALID.match(t):
        raise StudioError("Das sieht nicht nach einem Hugging-Face-Token aus. Er beginnt mit „hf_“ und enthaelt nur Buchstaben, Ziffern, _ und -.")
    return t


def _read(file: Path) -> str | None:
    try:
        t = json.loads(Path(file).read_text("utf-8")).get("token")
    except (OSError, ValueError, AttributeError):
        return None
    return t if isinstance(t, str) and _VALID.match(t) else None


def get(file: Path | None = None) -> str | None:
    t = _read(file or FILE)
    if t:
        return t
    for n in ENV_NAMES:
        v = (os.environ.get(n) or "").strip()
        if _VALID.match(v):
            return v
    return None


def save(token: str, file: Path | None = None) -> None:
    t = check(token)
    file = Path(file or FILE)
    file.parent.mkdir(parents=True, exist_ok=True)
    tmp = file.with_name(file.name + ".tmp")
    tmp.write_text(json.dumps({"token": t}), "utf-8")
    try:
        os.chmod(tmp, 0o600)
    except OSError:
        pass
    os.replace(tmp, file)


def clear(file: Path | None = None) -> None:
    Path(file or FILE).unlink(missing_ok=True)


def status(file: Path | None = None) -> dict:
    """Nur Angaben ohne Geheimnis: ob und woher ein Token da ist und die letzten vier Zeichen."""
    t = _read(file or FILE)
    source = "file" if t else None
    if not t:
        for n in ENV_NAMES:
            v = (os.environ.get(n) or "").strip()
            if _VALID.match(v):
                t, source = v, "env"
                break
    return {"set": bool(t), "source": source, "hint": f"hf_…{t[-4:]}" if t else None}
