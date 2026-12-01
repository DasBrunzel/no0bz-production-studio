"""Test: Gesichts-Korrektur Bild fuer Bild an einem Clip (Machbarkeit, Flackern, Zeit). Testwerkzeug, kein Studio-Feature.

Ablauf je Bild: Gesicht suchen -> Ausschnitt -> Klein 9B zeichnet das Gesicht nach der Referenz -> weich zurueckblenden (wie `face_fix`).
Misst Aehnlichkeit zur Referenz vorher/nachher je Bild und das Flackern (mittlere Bildaenderung im Gesichtsausschnitt zwischen Nachbarbildern).
Aufruf: PYTHONPATH=src .venv/bin/python scripts/clip_face_fix_test.py --clip CLIP.mp4 --ref PORTRAIT.png --out DIR [--max-frames N]
Braucht ffmpeg im Pfad.
"""
import argparse
import json
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from no0bz_production_studio import face_fix  # noqa: E402
from no0bz_production_studio.comfy_client import ComfyClient  # noqa: E402
from no0bz_production_studio.config import load_settings  # noqa: E402
from no0bz_production_studio.engine import Engine, GenerationRequest  # noqa: E402
from no0bz_production_studio.qc.face import FaceEngine, cosine  # noqa: E402
from no0bz_production_studio.results import ResultStore  # noqa: E402
from no0bz_production_studio.roles import Reference  # noqa: E402
from no0bz_production_studio.workflows import WorkflowRegistry  # noqa: E402


def flicker(frames, box):
    crops = [np.asarray(f.crop(box).convert("L"), dtype=np.float32) for f in frames]
    d = [float(np.abs(a - b).mean()) for a, b in zip(crops, crops[1:])]
    return round(float(np.mean(d)), 2), round(float(np.max(d)), 2)


def main():
    a = argparse.ArgumentParser()
    a.add_argument("--clip", required=True)
    a.add_argument("--ref", required=True)
    a.add_argument("--out", required=True)
    a.add_argument("--max-frames", type=int, default=0)
    o = a.parse_args()
    out = Path(o.out)
    out.mkdir(parents=True, exist_ok=True)
    s = load_settings()
    eng = Engine(ComfyClient(s.comfy_url), WorkflowRegistry(s.workflows_dir), ResultStore(out / "_tmp"))
    fe = FaceEngine()
    ref_emb = fe.faces(o.ref)[0].embedding
    tmp = Path(tempfile.mkdtemp())
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", o.clip, str(tmp / "f_%03d.png")], check=True)
    files = sorted(tmp.glob("f_*.png"))
    if o.max_frames:
        files = files[:o.max_frames]
    orig, fixed, rows = [], [], []
    t0 = time.time()
    for i, f in enumerate(files):
        img = Image.open(f).convert("RGB")
        orig.append(img)
        faces = fe.faces(str(f))
        if not faces:
            fixed.append(img)
            rows.append({"frame": i, "face": False})
            continue
        face = max(faces, key=lambda x: (x.bbox[2] - x.bbox[0]))
        box = face_fix.crop_box(img.size, face.bbox)
        side = box[2] - box[0]
        target = max(640, min(1024, side)) // 16 * 16
        cp = tmp / f"crop_{i}.png"
        img.crop(box).resize((target, target), Image.LANCZOS).save(cp)
        got = []
        req = GenerationRequest(scene=face_fix.PROMPTS["flux2_9b"], refs=[Reference(str(cp), "style", "crop"), Reference(o.ref, "character", "ref")], fmt="1:1",
                                engine="flux2_9b", workflow_id=face_fix.WORKFLOWS["flux2_9b"], project="t", name=f"c{i}", seed=42, raw_prompt=True,
                                width=target, height=target, expert=True)
        eng.generate(req, on_result=got.append)
        res = face_fix.blend_back(img, Image.open(got[0]["path"]).convert("RGB"), box, face.bbox)
        rp = tmp / f"fix_{i}.png"
        res.save(rp)
        fa = fe.faces(str(rp))
        sim_b = float(cosine(face.embedding, ref_emb))
        sim_a = float(cosine(max(fa, key=lambda x: x.bbox[2] - x.bbox[0]).embedding, ref_emb)) if fa else None
        fixed.append(res)
        rows.append({"frame": i, "face": True, "face_px": int(side / 2.6), "box": list(box), "before": round(sim_b, 3), "after": round(sim_a, 3) if sim_a is not None else None})
        print(rows[-1], f"{time.time() - t0:.0f} s", flush=True)
    for i, im in enumerate(fixed):
        im.save(tmp / f"o_{i:03d}.png")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-framerate", "24", "-i", str(tmp / "o_%03d.png"), "-c:v", "libx264", "-pix_fmt", "yuv420p", str(out / "fixed.mp4")], check=True)
    boxes = [r["box"] for r in rows if r.get("face")]
    summary = {"frames": len(files), "seconds": round(time.time() - t0)}
    if boxes:
        b = tuple(boxes[len(boxes) // 2])
        summary["flicker_original_mean_max"] = flicker(orig, b)
        summary["flicker_fixed_mean_max"] = flicker(fixed, b)
        bs = [r["before"] for r in rows if r.get("face")]
        as_ = [r["after"] for r in rows if r.get("after") is not None]
        summary["sim_before_mean"] = round(float(np.mean(bs)), 3)
        summary["sim_after_mean"] = round(float(np.mean(as_)), 3) if as_ else None
        summary["sim_after_std"] = round(float(np.std(as_)), 3) if as_ else None
    (out / "summary.json").write_text(json.dumps({"summary": summary, "rows": rows}, indent=1))
    print(json.dumps(summary, indent=1))


if __name__ == "__main__":
    main()
