"""Konfiguration aus config/local.toml (nicht versioniert) und Umgebungsvariablen."""
import os
import tomllib
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


@dataclass
class Settings:
    comfy_url: str = "http://127.0.0.1:8188"
    data_dir: Path = ROOT / "studio_data"
    workflows_dir: Path = ROOT / "workflows"


def load_settings(config_file: Path | None = None) -> Settings:
    s = Settings()
    cfg = config_file or ROOT / "config" / "local.toml"
    data = {}
    if cfg.is_file():
        data = tomllib.loads(cfg.read_text(encoding="utf-8"))
    c = data.get("comfyui", {})
    if c.get("host") or c.get("port"):
        s.comfy_url = f"http://{c.get('host', '127.0.0.1')}:{c.get('port', 8188)}"
    if data.get("paths", {}).get("data_dir"):
        s.data_dir = Path(data["paths"]["data_dir"]).expanduser()
    s.comfy_url = os.environ.get("COMFYUI_URL", s.comfy_url).rstrip("/")
    if os.environ.get("STUDIO_DATA_DIR"):
        s.data_dir = Path(os.environ["STUDIO_DATA_DIR"]).expanduser()
    return s
