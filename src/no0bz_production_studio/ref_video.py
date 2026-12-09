"""Video-Referenzen fuer H3 Ref2VA (`<Video 1>` im Prompt): Aufbereitung mit ffmpeg und Einbau in den Workflow.

Der H3-Knoten erwartet Referenzvideos mit 24 Bildern/s und 2 bis 15 s Laenge (Tooltip des Knotens). Eine hochgeladene Datei wird auf
24 fps gebracht, auf hoechstens `max_secs` gekuerzt und auf die Pixelflaeche des Zielclips verkleinert (Seitenverhaeltnis bleibt,
Seiten durch 32 teilbar); der Ton bleibt erhalten (Soundtrack des Referenzvideos). Das Original bleibt unveraendert.
"""
import json
import shutil
import subprocess
from pathlib import Path

from .errors import StudioError

VIDEO_SUFFIXES = {".mp4", ".mov", ".mkv", ".webm", ".m4v"}
MAX_VIDEO_BYTES = 200 * 1024 * 1024
MIN_SECS, MAX_SECS = 2.0, 15.0


def tool(name: str) -> str:
    p = shutil.which(name)
    if not p:
        raise StudioError(f"{name} wird fuer Video-Referenzen gebraucht, ist aber nicht installiert (Linux: Paket ffmpeg, Windows: ffmpeg in den PATH).")
    return p


def check_video(path) -> Path:
    p = Path(path)
    if p.suffix.lower() not in VIDEO_SUFFIXES:
        raise StudioError(f"Video-Typ {p.suffix or '?'} nicht erlaubt (mp4, mov, mkv, webm, m4v).")
    if not p.is_file():
        raise StudioError(f"Video-Referenz nicht gefunden: {p.name}")
    if p.stat().st_size > MAX_VIDEO_BYTES:
        raise StudioError("Video-Datei zu gross (max. 200 MB).")
    return p


def probe(path) -> dict:
    r = subprocess.run([tool("ffprobe"), "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height,r_frame_rate:format=duration",
                        "-of", "json", str(path)], capture_output=True, text=True)
    try:
        d = json.loads(r.stdout)
        n, _, dn = str(d["streams"][0].get("r_frame_rate", "0/1")).partition("/")
        fps = float(n) / float(dn or 1) if float(dn or 1) else 0.0
        return {"w": int(d["streams"][0]["width"]), "h": int(d["streams"][0]["height"]), "secs": float(d["format"]["duration"]), "fps": fps}
    except (ValueError, KeyError, IndexError, ZeroDivisionError):
        raise StudioError(f"{Path(path).name} ist kein lesbares Video.")


def target_size(w: int, h: int, area: int) -> tuple[int, int]:
    """Seitenverhaeltnis von w:h beibehalten, Flaeche ca. `area`, beide Seiten Vielfache von 32 (mindestens 64)."""
    k = (area / (w * h)) ** 0.5
    return max(64, round(w * k / 32) * 32), max(64, round(h * k / 32) * 32)


def fit_clip(w: int, h: int, secs: float, fps: float, max_w: int = 768, max_h: int = 448, max_frames: int = 97) -> dict:
    """Groesse und Laenge fuer die LTX-Nachbearbeitung (Deblur): Seitenverhaeltnis bleibt, Seiten durch 32 teilbar und
    hoechstens max_w x max_h (hochkant: getauscht), Bilder 8*k+1 (hoechstens max_frames). Nur 24-fps-Clips (LTX-Takt)."""
    if abs(fps - 24.0) > 0.5:
        raise StudioError(f"Der Clip hat {fps:.0f} Bilder/s; die LTX-Nachbearbeitung rechnet mit 24. Den Clip vor der 48-fps-Nachbearbeitung verwenden.")
    mw, mh = (max_w, max_h) if w >= h else (max_h, max_w)
    k = min(mw / w, mh / h)
    tw, th = max(64, int(w * k) // 32 * 32), max(64, int(h * k) // 32 * 32)
    n = int(secs * 24 + 0.5)
    frames = min(max_frames, (n - 1) // 8 * 8 + 1)
    if frames < 25:
        raise StudioError("Der Clip ist zu kurz (mindestens 1,1 s).")
    return {"VID_W": tw, "VID_H": th, "FRAMES": frames}


def prepare(src, dst, max_secs: float = 12.0, area: int = 640 * 352) -> dict:
    """Schreibt `dst` (mp4, H.264/AAC, 24 fps, gekuerzt, verkleinert) und liefert Laenge und Groesse."""
    src = check_video(src)
    info = probe(src)
    if info["secs"] < MIN_SECS:
        raise StudioError(f"Video-Referenz zu kurz ({info['secs']:.1f} s, mindestens {MIN_SECS:g} s).")
    secs = round(min(max_secs, MAX_SECS, info["secs"]), 2)
    w, h = target_size(info["w"], info["h"], area)
    dst = Path(dst)
    dst.parent.mkdir(parents=True, exist_ok=True)
    cmd = [tool("ffmpeg"), "-v", "error", "-y", "-i", str(src), "-t", f"{secs}", "-vf", f"fps=24,scale={w}:{h}:flags=lanczos",
           "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "16", "-c:a", "aac", "-ar", "44100", "-ac", "2", str(dst)]
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        raise StudioError(f"ffmpeg konnte {src.name} nicht aufbereiten: {r.stderr.strip()[-200:]}")
    return {"secs": secs, "w": w, "h": h}


def add_to_workflow(wf: dict, names: list[str], node_id: str = "5") -> None:
    """Haengt Referenzvideos (Bilder + Ton aus dem Video) an den H3-Knoten `node_id` des gerenderten Workflows."""
    for i, n in enumerate(names):
        wf[f"9{i}0"] = {"class_type": "LoadVideo", "inputs": {"file": n}}
        wf[f"9{i}1"] = {"class_type": "GetVideoComponents", "inputs": {"video": [f"9{i}0", 0]}}
        wf[node_id]["inputs"][f"ref_videos.ref_video_{i}"] = [f"9{i}1", 0]
        wf[node_id]["inputs"][f"ref_video_audios.ref_video_audio_{i}"] = [f"9{i}1", 1]
