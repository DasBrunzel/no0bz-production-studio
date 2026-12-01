"""Gesichts-Korrektur fuer Clips: Bilder des Clips einzeln korrigieren (wie `face_fix`) und wieder zu einem Clip zusammensetzen.

Messung 2026-12-01 (22 Bilder, 1152x640): Aehnlichkeit zum Portraet im Mittel 0,49 -> 0,91 (Streuung 0,009), Flackern im Gesichtsausschnitt
unveraendert (5,80 -> 5,88), ca. 31 s je Bild. Braucht ffmpeg (und fuer die Bildrate ffprobe) im Pfad. Das Original bleibt unveraendert.
"""
import shutil
import subprocess
import tempfile
from dataclasses import dataclass, field
from pathlib import Path

from .errors import StudioError

MAX_FRAMES = 60


@dataclass
class ClipFaceFixRequest:
    path: str                      # Ergebnispfad (Vorschaubild des Clips) relativ zum Ergebnisordner
    key: str                       # Karten-Schluessel des Charakters
    ref_path: str = ""             # Portraet-Datei (Quadrat aus dem Gesichts-Close-up des Editors oder ein Kartenbild)
    ref_source: str = ""           # Quelldatei in der Kartenmappe (fuer Herkunft/Alter), Dateiname
    ref_label: str = ""            # Anzeigename des Portraets
    seed: int | None = None
    kind: str = field(default="clip_face_fix", init=False)


def tool(name: str) -> str:
    p = shutil.which(name)
    if not p:
        raise StudioError(f"{name} wird fuer die Clip-Korrektur gebraucht, ist aber nicht installiert (Linux: Paket ffmpeg, Windows: ffmpeg in den PATH).")
    return p


def fps_of(video: Path) -> float:
    try:
        out = subprocess.run([tool("ffprobe"), "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=r_frame_rate", "-of", "csv=p=0", str(video)],
                             capture_output=True, text=True, check=True).stdout.strip()
        a, b = out.split("/")
        return float(a) / float(b)
    except (StudioError, ValueError, ZeroDivisionError, subprocess.CalledProcessError):
        return 24.0


def extract_frames(video: Path, outdir: Path) -> list[Path]:
    subprocess.run([tool("ffmpeg"), "-v", "error", "-y", "-i", str(video), str(Path(outdir) / "f_%04d.png")], check=True)
    files = sorted(Path(outdir).glob("f_*.png"))
    if not files:
        raise StudioError("Aus dem Clip konnten keine Bilder gelesen werden.")
    if len(files) > MAX_FRAMES:
        raise StudioError(f"Der Clip hat {len(files)} Bilder; die Korrektur ist auf {MAX_FRAMES} begrenzt (ca. 30 s je Bild).")
    return files


def encode(frames_dir: Path, fps: float, out: Path) -> None:
    subprocess.run([tool("ffmpeg"), "-v", "error", "-y", "-framerate", f"{fps:g}", "-i", str(Path(frames_dir) / "o_%04d.png"), "-c:v", "libx264", "-pix_fmt", "yuv420p",
                    str(out)], check=True)


def workdir() -> Path:
    return Path(tempfile.mkdtemp(prefix="clipfix_"))
