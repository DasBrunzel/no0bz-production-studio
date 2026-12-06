"""Konfiguration aus config/local.toml (nicht versioniert) und Umgebungsvariablen."""
import os
import tomllib
from dataclasses import dataclass, field
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


class ConfigError(Exception):
    """config/local.toml ist nicht lesbar; Meldung ist fuer Benutzer bestimmt (Deutsch)."""


@dataclass
class Settings:
    comfy_url: str = "http://127.0.0.1:8188"
    data_dir: Path = ROOT / "studio_data"
    workflows_dir: Path = ROOT / "workflows"
    reference_dirs: list = field(default_factory=list)  # Referenzordner (nur lesen)
    comfy_dir: Path | None = None                       # ComfyUI-Installation (main.py)
    comfy_host: str = "127.0.0.1"
    comfy_port: int = 8188
    ui_port: int = 8765
    disabled_modules: list = field(default_factory=list)
    network_enabled: bool = False                       # Zugriff aus dem Netz (nur mit Anmeldung)
    bind_host: str = "127.0.0.1"                         # Adresse, auf der die Oberflaeche lauscht (nur wenn network_enabled)
    allowed_hosts: list = field(default_factory=list)   # erlaubte Host-Namen/Adressen im Netzbetrieb (Schutz gegen DNS-Rebinding)
    production_file: Path = ROOT / "config" / "production_projects.json"   # registrierte Produktionsprojekte (lokal, nicht versioniert)
    ollama_url: str = ""                                 # optional: Ollama-Server im eigenen Netz (nur hier, nie in der Oberflaeche)


def load_settings(config_file: Path | None = None) -> Settings:
    s = Settings()
    cfg = config_file or ROOT / "config" / "local.toml"
    data = {}
    if cfg.is_file():
        try:
            data = tomllib.loads(cfg.read_text(encoding="utf-8"))
        except tomllib.TOMLDecodeError as e:
            raise ConfigError(f"{cfg.name} ist kein gueltiges TOML: {e}. Texte und Adressen muessen in Anfuehrungszeichen stehen, "
                              'z. B. allowed_hosts = ["192.168.178.112", "127.0.0.1"] (Adressen sind Texte).') from None
    c = data.get("comfyui", {})
    if c.get("host") or c.get("port"):
        s.comfy_url = f"http://{c.get('host', '127.0.0.1')}:{c.get('port', 8188)}"
    if data.get("paths", {}).get("data_dir"):
        s.data_dir = Path(data["paths"]["data_dir"]).expanduser()
    p = data.get("paths", {})
    s.reference_dirs = [Path(x).expanduser() for x in p.get("reference_dirs", []) if x]
    if c.get("install_dir"):
        s.comfy_dir = Path(c["install_dir"]).expanduser()
    s.comfy_host, s.comfy_port = c.get("host") or s.comfy_host, int(c.get("port") or s.comfy_port)
    if os.environ.get("COMFYUI_DIR"):
        s.comfy_dir = Path(os.environ["COMFYUI_DIR"]).expanduser()
    s.ui_port = int(data.get("ui", {}).get("port", s.ui_port))
    n = data.get("network", {})
    s.network_enabled = bool(n.get("enabled", False))
    s.bind_host = str(n.get("bind") or s.bind_host)
    s.allowed_hosts = [str(x).strip().lower() for x in n.get("allowed_hosts", []) if str(x).strip()]
    s.ollama_url = str(data.get("ollama", {}).get("url", "") or "").strip()
    s.disabled_modules = [str(x) for x in data.get("modules", {}).get("disabled", [])]
    s.comfy_url = os.environ.get("COMFYUI_URL", s.comfy_url).rstrip("/")
    if os.environ.get("STUDIO_DATA_DIR"):
        s.data_dir = Path(os.environ["STUDIO_DATA_DIR"]).expanduser()
    return s
