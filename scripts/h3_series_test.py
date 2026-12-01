"""Testreihen fuer H3 Ref2VA + LTX (+ RIFE/VSR): jede Reihe geht vom Maximum nach unten und endet beim ersten Erfolg.

Reihen: length (Laenge 15 s abwaerts, volle Kette), refs (9 Referenzbilder abwaerts, kurzer Clip), videos (3 Referenzvideos abwaerts),
portrait (9:16, volle Kette). Ergebnis je Lauf in OUT/series.jsonl (Zeit, Erfolg, Fehlertext). Testwerkzeug direkt ueber die ComfyUI-API.
Aufruf: PYTHONPATH=src python scripts/h3_series_test.py --out DIR --prompt-file P --audio A.wav --img B1 ... B9 --vid V1 V2 V3 [--only length,refs]
"""
import argparse
import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))
from make_test_workflows import h3_video_hd  # noqa: E402
from no0bz_production_studio.comfy_client import ComfyClient  # noqa: E402
from no0bz_production_studio.config import load_settings  # noqa: E402


def render(wf: dict, values: dict) -> dict:
    s = json.dumps(wf)
    for k, v in values.items():
        s = s.replace('"{{%s}}"' % k, json.dumps(v))
    return json.loads(s)


def graph(imgs, audio, prompt, w, h, frames, seed, post, vids=()):
    wf = h3_video_hd(len(imgs), post=post, audio=True)
    values = {"PROMPT": prompt, "SEED": seed, "VID_W": w, "VID_H": h, "FRAMES": frames, "AUDIO": audio, "AUDIO_SECS": round(frames / 24, 2)}
    values.update({f"REF{i + 1}": n for i, n in enumerate(imgs)})
    g = render(wf, values)
    # Der "{{PROMPT}}"-Teil im LTX-Text ist eingebettet (Teilstring)
    g["50"]["inputs"]["text"] = "8K Ultra high quality video. " + prompt
    for i, v in enumerate(vids):  # Referenzvideos: Bilder + Ton des Videos
        g[f"80{i}"] = {"class_type": "LoadVideo", "inputs": {"file": v}}
        g[f"81{i}"] = {"class_type": "GetVideoComponents", "inputs": {"video": [f"80{i}", 0]}}
        g["5"]["inputs"][f"ref_videos.ref_video_{i}"] = [f"81{i}", 0]
        g["5"]["inputs"][f"ref_video_audios.ref_video_audio_{i}"] = [f"81{i}", 1]
    return g


def run(c, name, g, out):
    t0 = time.time()
    rec = {"name": name, "ok": False}
    try:
        files = c.wait(c.queue(g), timeout=3 * 3600)
        vids = [f for f in files if f["filename"].endswith((".mp4", ".webm"))]
        if vids:
            (out / f"{name}.mp4").write_bytes(c.fetch_image(vids[-1]))
        rec["ok"] = bool(vids)
    except Exception as e:  # Fehlertext kuerzen, nicht abbrechen
        rec["error"] = str(e)[:400]
    rec["seconds"] = round(time.time() - t0)
    with open(out / "series.jsonl", "a", encoding="utf-8") as f:
        f.write(json.dumps(rec, ensure_ascii=False) + "\n")
    print(rec, flush=True)
    try:
        c.free_memory()
    except Exception:
        pass
    return rec["ok"]


def main():
    a = argparse.ArgumentParser()
    a.add_argument("--out", required=True)
    a.add_argument("--prompt-file", required=True)
    a.add_argument("--audio", required=True)
    a.add_argument("--img", nargs="+", required=True)
    a.add_argument("--vid", nargs="*", default=[])
    a.add_argument("--lengths", default="362,328,294,260", help="Laengen (Bilder) fuer die Reihe length, absteigend")
    a.add_argument("--only", default="length,refs,videos,portrait")
    o = a.parse_args()
    out = Path(o.out)
    out.mkdir(parents=True, exist_ok=True)
    prompt = Path(o.prompt_file).read_text("utf-8")
    c = ComfyClient(load_settings().comfy_url)
    imgs = [c.upload_image(p) for p in o.img]
    audio = c.upload_image(o.audio)
    vids = [c.upload_image(p) for p in o.vid]
    todo = o.only.split(",")
    if "length" in todo:  # Maximum laut Node: 362 Bilder (15 s); 17k+5
        for frames in [int(x) for x in o.lengths.split(",")]:
            if run(c, f"length_{frames}_r2", graph(imgs[:5], audio, prompt, 640, 352, frames, 7, True), out):
                break
    if "refs" in todo:
        for n in range(len(imgs), 1, -1):
            if run(c, f"refs_{n}", graph(imgs[:n], audio, prompt, 640, 352, 56, 7, False), out):
                break
    if "videos" in todo and vids:
        for n in range(len(vids), 0, -1):
            if run(c, f"videos_{n}", graph(imgs[:5], audio, prompt, 640, 352, 56, 7, False, vids[:n]), out):
                break
    if "portrait" in todo:
        run(c, "portrait_352x640", graph(imgs[:5], audio, prompt, 352, 640, 124, 7, True), out)


if __name__ == "__main__":
    main()
